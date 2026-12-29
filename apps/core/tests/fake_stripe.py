"""A small stand-in for the Stripe API, so tests drive the real Stripe SDK without a Stripe account.

It covers only what fbx Plus and the sellers call. `python tests/fake_stripe.py --webhook URL` also runs it on its
own and posts the signed events, for trying the site by hand.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import itertools
import json
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qsl, urlsplit

WEBHOOK_SECRET = "whsec_fake"
PERIOD_SECONDS = {"month": 30 * 86_400, "year": 365 * 86_400}
DECLINED_CARD = "0002"


def sign(event: dict[str, Any], secret: str = WEBHOOK_SECRET) -> tuple[bytes, dict[str, str]]:
    payload = json.dumps(event).encode()
    at = int(time.time())
    digest = hmac.new(secret.encode(), f"{at}.".encode() + payload, hashlib.sha256)
    return payload, {"Stripe-Signature": f"t={at},v1={digest.hexdigest()}"}


class FakeStripe:
    def __init__(self, webhook_url: str | None = None) -> None:
        self.webhook_url = webhook_url
        self.customers: dict[str, dict[str, Any]] = {}
        self.products: dict[str, dict[str, Any]] = {}
        self.prices: dict[str, dict[str, Any]] = {}
        self.subscriptions: dict[str, dict[str, Any]] = {}
        self.setup_intents: dict[str, dict[str, Any]] = {}
        self.payment_methods: dict[str, dict[str, Any]] = {}
        self.accounts: dict[str, dict[str, Any]] = {}
        self.idempotent: dict[str, dict[str, Any]] = {}
        self.refuse_path: str | None = None
        self.events: list[dict[str, Any]] = []
        self.requests: list[tuple[str, str, dict[str, Any]]] = []
        self._ids = itertools.count(1)
        self._server: ThreadingHTTPServer | None = None
        self.add_price("price_month", 490, "month")
        self.add_price("price_year", 3900, "year")

    def add_price(self, price_id: str, cents: int, interval: str, currency: str = "chf") -> None:
        self.prices[price_id] = {
            "id": price_id,
            "object": "price",
            "active": True,
            "currency": currency,
            "unit_amount": cents,
            "recurring": {"interval": interval},
            "lookup_key": None,
        }

    # What the member does in the card form, and what time does to a subscription.

    def confirm(self, client_secret: str, last4: str = "4242") -> dict[str, Any]:
        """Stripe.js confirmPayment / confirmSetup."""
        card = self._payment_method(last4)
        for intent in self.setup_intents.values():
            if intent["client_secret"] == client_secret:
                if last4 == DECLINED_CARD:
                    return {"error": {"code": "card_declined", "message": "Your card was declined."}}
                intent.update(status="succeeded", payment_method=card["id"])
                return {"setupIntent": {"id": intent["id"], "status": "succeeded"}}
        for subscription in self.subscriptions.values():
            invoice = subscription["latest_invoice"]
            if invoice["confirmation_secret"]["client_secret"] != client_secret:
                continue
            if last4 == DECLINED_CARD:
                self._emit("invoice.payment_failed", self._invoice_payload(subscription))
                return {"error": {"code": "card_declined", "message": "Your card was declined."}}
            subscription["default_payment_method"] = card["id"]
            self._pay(subscription)
            return {"paymentIntent": {"status": "succeeded"}}
        return {"error": {"code": "resource_missing", "message": "No such payment."}}

    def renew(self, subscription_id: str, declined: bool = False) -> None:
        """The paid period ends: cancel, renew or fail to renew."""
        subscription = self.subscriptions[subscription_id]
        item = subscription["items"]["data"][0]
        if subscription["cancel_at_period_end"]:
            subscription["status"] = "canceled"
            self._emit("customer.subscription.deleted", subscription)
            return
        item["current_period_end"] += PERIOD_SECONDS[item["price"]["recurring"]["interval"]]
        subscription["latest_invoice"] = self._invoice(item["price"], "subscription_cycle")
        if declined:
            subscription["status"] = "past_due"
            self._emit("customer.subscription.updated", subscription)
            self._emit("invoice.payment_failed", self._invoice_payload(subscription))
            return
        self._pay(subscription)

    # The API itself.

    def call(self, method: str, path: str, params: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        self.requests.append((method, path, params))
        resource, _, object_id = path.removeprefix("/v1/").partition("/")
        expand = params.pop("expand", [])
        store = getattr(self, resource, None)
        if store is None:
            return 404, {"error": {"type": "invalid_request_error", "message": f"No route {path}"}}
        if object_id and object_id not in store:
            return 404, {"error": {"type": "invalid_request_error", "code": "resource_missing", "message": f"No such {object_id}"}}
        if method == "GET" and not object_id:
            customer = params.get("customer")
            if customer and self.customers.get(customer, {"deleted": True}).get("deleted"):
                message = f"No such customer: '{customer}'"
                return 400, {
                    "error": {"type": "invalid_request_error", "code": "resource_missing", "message": message}
                }
            found = [item for item in store.values() if self._matches(item, params)]
            shown = [self._shown(item, [path.removeprefix("data.") for path in expand]) for item in found]
            return 200, {"object": "list", "data": shown, "has_more": False}
        if method == "GET":
            return 200, self._shown(store[object_id], expand)
        if resource == "customers" and method == "DELETE":
            return 200, self._delete_customer(object_id)
        if resource == "subscriptions":
            return 200, self._shown(self._change_subscription(method, object_id, params), expand)
        if object_id:
            return 404, {"error": {"type": "invalid_request_error", "message": "Not supported"}}
        created = self._create(resource, params)
        store[created["id"]] = created
        return 200, created

    def call_connect(
        self, method: str, path: str, params: dict[str, Any], headers: Any
    ) -> tuple[int, dict[str, Any]] | None:
        """Connected accounts. None when the path belongs to the platform's own objects."""
        if not path.startswith(("/v2/core/accounts", "/v1/balance_settings", "/v1/account_sessions")):
            return None
        self.requests.append((method, path, params))
        if path == self.refuse_path:
            return 500, {"error": {"type": "api_error", "message": "Try again"}}
        if path == "/v1/balance_settings":
            self.accounts[headers["Stripe-Account"]]["payouts"] = params["payments"]["payouts"]
            payouts = {**params["payments"]["payouts"], "automatic_transfer_rules_by_currency": None}
            return 200, {"object": "balance_settings", "payments": {"payouts": payouts}}
        if path == "/v1/account_sessions":
            return 200, {"object": "account_session", "client_secret": f"{params['account']}_secret_x"}
        if method == "GET":
            return 200, self.accounts[path.rsplit("/", 1)[1]]
        key = headers["Idempotency-Key"]
        if key not in self.idempotent:
            account = {
                "id": f"acct_{next(self._ids)}",
                "object": "v2.core.account",
                "configuration": {
                    "merchant": {"capabilities": {"card_payments": {"status": "restricted"}}},
                    "recipient": {
                        "capabilities": {"stripe_balance": {"stripe_transfers": {"status": "restricted"}}}
                    },
                },
                "requirements": {"summary": {"minimum_deadline": {"status": "currently_due"}}},
            }
            self.accounts[account["id"]] = self.idempotent[key] = account
        return 200, self.idempotent[key]

    def verify(self, account_id: str) -> None:
        """The seller finished onboarding and Stripe accepted it."""
        account = self.accounts[account_id]
        configuration = account["configuration"]
        configuration["merchant"]["capabilities"]["card_payments"]["status"] = "active"
        recipient = configuration["recipient"]["capabilities"]
        recipient["stripe_balance"]["stripe_transfers"]["status"] = "active"
        account["requirements"] = {"entries": []}

    def _create(self, resource: str, params: dict[str, Any]) -> dict[str, Any]:
        prefix = {"customers": "cus", "products": "prod", "prices": "price", "setup_intents": "seti"}[resource]
        created = {"id": f"{prefix}_{next(self._ids)}", "object": resource[:-1], "active": True, **params}
        if resource == "prices":
            created["unit_amount"] = int(params["unit_amount"])
        if resource == "setup_intents":
            created.update(status="requires_payment_method", client_secret=f"{created['id']}_secret_x")
        return created

    def _delete_customer(self, customer_id: str) -> dict[str, Any]:
        """Ends active plans and forgets the cards. A deleted customer can still be retrieved."""
        for subscription in self.subscriptions.values():
            if subscription["customer"] == customer_id and subscription["status"] in ("active", "past_due"):
                self._change_subscription("DELETE", subscription["id"], {})
        self.customers[customer_id] = {"id": customer_id, "object": "customer", "deleted": True}
        return self.customers[customer_id]

    def _change_subscription(self, method: str, object_id: str, params: dict[str, Any]) -> dict[str, Any]:
        if method == "DELETE":
            subscription = self.subscriptions[object_id]
            was_incomplete = subscription["status"] == "incomplete"
            subscription["status"] = "incomplete_expired" if was_incomplete else "canceled"
            self._emit("customer.subscription.deleted", subscription)
            return subscription
        if object_id:
            subscription = self.subscriptions[object_id]
            if "cancel_at_period_end" in params:
                cancel = params["cancel_at_period_end"].lower() == "true"
                subscription["cancel_at_period_end"] = cancel
                subscription["canceled_at"] = int(time.time() * 1000) if cancel else None
            if "default_payment_method" in params:
                subscription["default_payment_method"] = params["default_payment_method"]
            self._emit("customer.subscription.updated", subscription)
            return subscription
        price = self.prices[params["items"]["0"]["price"]]
        subscription = {
            "id": f"sub_{next(self._ids)}",
            "object": "subscription",
            "customer": params["customer"],
            "status": "incomplete",
            "metadata": params["metadata"],
            "cancel_at": None,
            "cancel_at_period_end": False,
            "canceled_at": None,
            "default_payment_method": None,
            "items": {
                "object": "list",
                "data": [
                    {
                        "id": f"si_{next(self._ids)}",
                        "object": "subscription_item",
                        "price": price,
                        "current_period_end": int(time.time()) + PERIOD_SECONDS[price["recurring"]["interval"]],
                    }
                ],
            },
            "latest_invoice": self._invoice(price, "subscription_create"),
        }
        self.subscriptions[subscription["id"]] = subscription
        self._emit("customer.subscription.created", subscription)
        return subscription

    def _invoice(self, price: dict[str, Any], reason: str) -> dict[str, Any]:
        number = next(self._ids)
        return {
            "id": f"in_{number}",
            "object": "invoice",
            "number": f"FBX-{number:04}",
            "invoice_pdf": f"https://pay.stripe.com/invoice/in_{number}/pdf?s=ap",
            "status": "open",
            "billing_reason": reason,
            "currency": price["currency"],
            "amount_due": price["unit_amount"],
            "amount_paid": 0,
            "confirmation_secret": {"type": "payment_intent", "client_secret": f"pi_{number}_secret_x"},
        }

    def _pay(self, subscription: dict[str, Any]) -> None:
        invoice = subscription["latest_invoice"]
        invoice.update(status="paid", amount_paid=invoice["amount_due"])
        subscription["status"] = "active"
        self._emit("customer.subscription.updated", subscription)
        self._emit("invoice.paid", self._invoice_payload(subscription))

    def _invoice_payload(self, subscription: dict[str, Any]) -> dict[str, Any]:
        invoice = {key: value for key, value in subscription["latest_invoice"].items() if key != "confirmation_secret"}
        details = {"subscription": subscription["id"], "metadata": subscription["metadata"]}
        return {**invoice, "parent": {"type": "subscription_details", "subscription_details": details}}

    def _payment_method(self, last4: str) -> dict[str, Any]:
        method = {
            "id": f"pm_{next(self._ids)}",
            "object": "payment_method",
            "card": {"brand": "visa", "last4": last4, "exp_month": 12, "exp_year": 2030},
        }
        self.payment_methods[method["id"]] = method
        return method

    def _shown(self, item: dict[str, Any], expand: list[str]) -> dict[str, Any]:
        """Stripe returns ids for related objects unless the call expands them."""
        shown = dict(item)
        if "latest_invoice" in shown:
            invoice = shown["latest_invoice"]
            if "latest_invoice.confirmation_secret" not in expand:
                shown["latest_invoice"] = invoice["id"]
        if shown.get("default_payment_method") and "default_payment_method" in expand:
            shown["default_payment_method"] = self.payment_methods[shown["default_payment_method"]]
        return shown

    @staticmethod
    def _matches(item: dict[str, Any], params: dict[str, Any]) -> bool:
        if "customer" in params and item.get("customer") != params["customer"]:
            return False
        return "lookup_keys" not in params or item.get("lookup_key") in params["lookup_keys"]

    def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        event = {
            "id": f"evt_{next(self._ids)}",
            "object": "event",
            "type": event_type,
            "data": {"object": self._shown(json.loads(json.dumps(data)), [])},
        }
        self.events.append(event)
        if self.webhook_url:
            threading.Thread(target=self._deliver, args=(event,), daemon=True).start()

    def _deliver(self, event: dict[str, Any]) -> None:
        payload, headers = sign(event)
        request = urllib.request.Request(self.webhook_url, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(request, timeout=30) as response:
            print(f"webhook {event['type']} -> {response.status}", flush=True)

    def serve(self, port: int = 0) -> str:
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def _handle(self) -> None:
                url = urlsplit(self.path)
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
                if self.headers.get("Content-Type") == "application/json" and body:
                    params = json.loads(body)
                else:
                    params = _nested(parse_qsl(url.query) + parse_qsl(body))
                if url.path == "/test/confirm":
                    code, answer = 200, fake.confirm(params["client_secret"], params["last4"])
                elif url.path == "/test/renew":
                    fake.renew(params["subscription"], declined=params.get("declined") == "1")
                    code, answer = 200, {}
                elif connect := fake.call_connect(self.command, url.path, params, self.headers):
                    code, answer = connect
                else:
                    code, answer = fake.call(self.command, url.path, params)
                content = json.dumps(answer).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(content)

            do_GET = do_POST = do_DELETE = _handle

            def log_message(self, *_args: Any) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        threading.Thread(target=self._server.serve_forever, args=(0.01,), daemon=True).start()
        return f"http://127.0.0.1:{self._server.server_port}"

    def close(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()


def _nested(pairs: list[tuple[str, str]]) -> dict[str, Any]:
    """`items[0][price]=x` to {"items": {"0": {"price": "x"}}}; `expand[0]` and `lookup_keys[0]` to lists."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        head, *rest = key.replace("]", "").split("[")
        if head in ("expand", "lookup_keys"):
            result.setdefault(head, []).append(value)
            continue
        target = result
        for part, following in zip([head, *rest], rest):
            target = target.setdefault(part, {})
        target[[head, *rest][-1]] = value
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=12111)
    parser.add_argument("--webhook", required=True)
    options = parser.parse_args()
    print(FakeStripe(options.webhook).serve(options.port), flush=True)
    threading.Event().wait()
