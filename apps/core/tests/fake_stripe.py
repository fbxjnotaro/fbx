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
        self.tax_rates: dict[str, dict[str, Any]] = {}
        self.invoices: dict[str, dict[str, Any]] = {}
        self.invoiceitems: dict[str, dict[str, Any]] = {}
        self.invoice_payments: dict[str, dict[str, Any]] = {}
        self.refunded: dict[str, int] = {}
        self.disputed: set[str] = set()
        self.payouts: dict[str, dict[str, Any]] = {}
        # What each seller could send to the bank right now, in cents.
        self.available: dict[str, int] = {}
        self.idempotent: dict[str, dict[str, Any]] = {}
        self.base = ""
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
        for invoice in self.invoices.values():
            secret = (invoice.get("confirmation_secret") or {}).get("client_secret")
            if secret != client_secret:
                continue
            if invoice["status"] in ("paid", "void"):
                return {"error": {"code": "invoice_not_payable", "message": "This invoice cannot be paid."}}
            if last4 == DECLINED_CARD:
                return {"error": {"code": "card_declined", "message": "Your card was declined."}}
            self._pay_ticket(invoice)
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

    def call(
        self, method: str, path: str, params: dict[str, Any], headers: Any | None = None
    ) -> tuple[int, dict[str, Any]]:
        self.requests.append((method, path, params))
        key = headers.get("Idempotency-Key") if headers is not None else None
        if key and key in self.idempotent:
            stored = self.idempotent[key]
            return stored["_status"], stored["_body"]
        if path == self.refuse_path:
            answer = (500, {"error": {"type": "api_error", "message": "Try again"}})
            if key:
                self.idempotent[key] = {"_status": 500, "_body": answer[1]}
            return answer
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
        if key:
            self.idempotent[key] = {"_status": 200, "_body": created}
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

    def call_payouts(
        self, method: str, path: str, params: dict[str, Any], headers: Any
    ) -> tuple[int, dict[str, Any]] | None:
        """What a payout to a seller needs: the state of each payment, the balance and the payout."""
        if not path.startswith(("/v1/payment_intents/", "/v1/balance", "/v1/payouts")):
            return None
        if path.startswith("/v1/balance_settings"):
            return None
        self.requests.append((method, path, params))
        account = headers.get("Stripe-Account")
        if path.startswith("/v1/payment_intents/"):
            intent = path.rsplit("/", 1)[1]
            invoice = next(i for i in self.invoices.values() if i.get("payment_intent") == intent)
            back = self.refunded.get(intent, 0)
            charge = {
                "id": f"ch_{intent}",
                "object": "charge",
                "amount_refunded": back,
                "refunded": back >= invoice["total"],
                "disputed": intent in self.disputed,
            }
            return 200, {"id": intent, "object": "payment_intent", "latest_charge": charge}
        if path == "/v1/balance":
            amount = self.available.get(account, 0)
            return 200, {"object": "balance", "available": [{"amount": amount, "currency": "chf"}]}
        if method == "GET":
            return 200, self.payouts[path.rsplit("/", 1)[1]]
        key = headers["Idempotency-Key"]
        if key not in self.idempotent:
            if path == self.refuse_path:
                error = {"type": "invalid_request_error", "message": "No external account"}
                self.idempotent[key] = {"_status": 400, "_body": {"error": error}}
            else:
                payout = {
                    "id": f"po_{next(self._ids)}",
                    "object": "payout",
                    "amount": int(params["amount"]),
                    "currency": params["currency"],
                    "status": "pending",
                    "account": account,
                }
                self.payouts[payout["id"]] = payout
                self.available[account] -= payout["amount"]
                self.idempotent[key] = {"_status": 200, "_body": payout}
        return self.idempotent[key]["_status"], self.idempotent[key]["_body"]

    def call_invoices(
        self, method: str, path: str, params: dict[str, Any], headers: Any
    ) -> tuple[int, dict[str, Any]] | None:
        prefixes = (
            "/v1/tax_rates",
            "/v1/invoices",
            "/v1/invoiceitems",
            "/v1/invoice_payments",
        )
        if not path.startswith(prefixes):
            return None
        self.requests.append((method, path, params))
        key = headers.get("Idempotency-Key")
        if key and key in self.idempotent:
            stored = self.idempotent[key]
            return stored["_status"], stored["_body"]
        if path == self.refuse_path or path.rstrip("/").endswith(self.refuse_path or "---"):
            answer = (500, {"error": {"type": "api_error", "message": "Try again"}})
            if key:
                self.idempotent[key] = {"_status": 500, "_body": answer[1]}
            return answer
        code, body = self._invoice_route(method, path, params)
        if key:
            self.idempotent[key] = {"_status": code, "_body": body}
        return code, body

    def _invoice_route(
        self, method: str, path: str, params: dict[str, Any]
    ) -> tuple[int, dict[str, Any]]:
        expand = params.pop("expand", []) if isinstance(params.get("expand"), list) else []
        if path == "/v1/tax_rates" and method == "GET":
            found = [
                rate
                for rate in self.tax_rates.values()
                if (params.get("active") in (None, "true", True) and rate["active"])
                and (params.get("inclusive") in (None, "true", True) and rate["inclusive"] or params.get("inclusive") in (None, "false", False))
            ]
            if params.get("inclusive") in ("true", True):
                found = [rate for rate in found if rate["inclusive"]]
            return 200, {"object": "list", "data": found, "has_more": False}
        if path == "/v1/tax_rates" and method == "POST":
            rate = {
                "id": f"txr_{next(self._ids)}",
                "object": "tax_rate",
                "display_name": params["display_name"],
                "percentage": float(params["percentage"]),
                "inclusive": str(params.get("inclusive")).lower() == "true",
                "country": params.get("country"),
                "active": True,
            }
            self.tax_rates[rate["id"]] = rate
            return 200, rate
        if path == "/v1/invoices" and method == "POST":
            invoice = {
                "id": f"in_{next(self._ids)}",
                "object": "invoice",
                "status": "draft",
                "customer": params["customer"],
                "currency": params["currency"],
                "total": 0,
                "amount_paid": 0,
                "number": None,
                "metadata": params.get("metadata") or {},
                "issuer": params.get("issuer"),
                "on_behalf_of": params.get("on_behalf_of"),
                "transfer_data": params.get("transfer_data"),
                "application_fee_amount": int(params.get("application_fee_amount") or 0),
                "payment_settings": params.get("payment_settings"),
                "rendering": params.get("rendering"),
                "footer": params.get("footer"),
                "collection_method": params.get("collection_method"),
                "auto_advance": params.get("auto_advance"),
                "total_taxes": [],
                "invoice_pdf": None,
                "confirmation_secret": None,
                "lines": [],
            }
            self.invoices[invoice["id"]] = invoice
            return 200, invoice
        if path.startswith("/v1/invoices/") and method == "GET":
            invoice = self.invoices.get(path.rsplit("/", 1)[1])
            if invoice is None:
                return 404, {"error": {"message": "No such invoice"}}
            return 200, self._shown_invoice(invoice, expand)
        if path.endswith("/finalize") and method == "POST":
            invoice_id = path.split("/")[3]
            invoice = self.invoices[invoice_id]
            items = [item for item in self.invoiceitems.values() if item["invoice"] == invoice_id]
            total = sum(int(item["amount"]) for item in items)
            taxes = []
            for item in items:
                for tax_id in item.get("tax_rates") or []:
                    rate = self.tax_rates[tax_id]
                    amount = round(int(item["amount"]) * rate["percentage"] / (100 + rate["percentage"]))
                    taxes.append({"amount": amount, "tax_behavior": "inclusive"})
            number = next(self._ids)
            pi = f"pi_{number}"
            invoice.update(
                status="open",
                total=total,
                number=f"FBX-{number:04}",
                total_taxes=taxes,
                invoice_pdf=f"{self.base}/test/invoice.pdf",
                confirmation_secret={"type": "payment_intent", "client_secret": f"{pi}_secret_x"},
                payment_intent=pi,
            )
            payment = {
                "id": f"inpay_{number}",
                "object": "invoice_payment",
                "invoice": invoice_id,
                "status": "open",
                "payment": {"payment_intent": pi},
            }
            self.invoice_payments[payment["id"]] = payment
            return 200, self._shown_invoice(invoice, expand or ["confirmation_secret"])
        if path.endswith("/void") and method == "POST":
            invoice = self.invoices[path.split("/")[3]]
            invoice["status"] = "void"
            for payment in self.invoice_payments.values():
                if payment["invoice"] == invoice["id"]:
                    payment["status"] = "canceled"
            return 200, invoice
        if path == "/v1/invoiceitems" and method == "POST":
            rates = params.get("tax_rates") or []
            if isinstance(rates, dict):
                rates = list(rates.values())
            item = {
                "id": f"ii_{next(self._ids)}",
                "object": "invoiceitem",
                "customer": params["customer"],
                "invoice": params["invoice"],
                "amount": int(params["amount"]),
                "currency": params["currency"],
                "description": params.get("description"),
                "tax_rates": rates,
            }
            self.invoiceitems[item["id"]] = item
            return 200, item
        if path == "/v1/invoice_payments" and method == "GET":
            found = [
                payment
                for payment in self.invoice_payments.values()
                if payment["invoice"] == params.get("invoice")
                and (not params.get("status") or payment["status"] == params["status"])
            ]
            return 200, {"object": "list", "data": found, "has_more": False}
        return 404, {"error": {"message": f"No route {path}"}}

    def _shown_invoice(self, invoice: dict[str, Any], expand: list[str]) -> dict[str, Any]:
        shown = dict(invoice)
        if "confirmation_secret" not in expand:
            shown.pop("confirmation_secret", None)
        return shown

    def _pay_ticket(self, invoice: dict[str, Any]) -> None:
        invoice.update(status="paid", amount_paid=invoice["total"])
        seller = invoice["transfer_data"]["destination"]
        share = invoice["total"] - invoice["application_fee_amount"]
        self.available[seller] = self.available.get(seller, 0) + share
        for payment in self.invoice_payments.values():
            if payment["invoice"] == invoice["id"]:
                payment["status"] = "paid"
        payload = {key: value for key, value in invoice.items() if key != "confirmation_secret"}
        self._emit("invoice.paid", payload)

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
                elif url.path == "/test/invoice.pdf":
                    content = b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
                    self.send_response(200)
                    self.send_header("Content-Type", "application/pdf")
                    self.send_header("Content-Length", str(len(content)))
                    self.end_headers()
                    self.wfile.write(content)
                    return
                elif connect := fake.call_connect(self.command, url.path, params, self.headers):
                    code, answer = connect
                elif payouts := fake.call_payouts(self.command, url.path, params, self.headers):
                    code, answer = payouts
                elif invoices := fake.call_invoices(self.command, url.path, params, self.headers):
                    code, answer = invoices
                else:
                    code, answer = fake.call(self.command, url.path, params, self.headers)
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
        self.base = f"http://127.0.0.1:{self._server.server_port}"
        return self.base

    def close(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()


def _nested(pairs: list[tuple[str, str]]) -> dict[str, Any]:
    """`items[0][price]=x` to {"items": {"0": {"price": "x"}}}; `expand[0]` and `lookup_keys[0]` to lists."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        head, *rest = key.replace("]", "").split("[")
        if head in ("expand", "lookup_keys", "preferred_locales", "tax_rates"):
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
