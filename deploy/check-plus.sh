#!/usr/bin/env bash
# Check the fbx Plus settings against Stripe. Read-only: changes nothing and prints no keys.
#   ./deploy/check-plus.sh            project of the checked-out branch (main: fbx-prod, else fbx-staging)
#   ./deploy/check-plus.sh fbx-prod   a named compose project
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if [[ "$(git branch --show-current)" == main ]]; then DEFAULT=fbx-prod; else DEFAULT=fbx-staging; fi
PROJECT="${1:-$DEFAULT}"
echo "--- $PROJECT"
docker compose -p "$PROJECT" -f docker-compose.yml -f docker-compose.deploy.yml exec -T core python - <<'PY'
import json, re
from datetime import datetime, timezone
from sqlalchemy import func, select
from fbx_platform.config import get_settings
from fbx_platform.database import SessionLocal
from fbx_platform.models import PlusSubscription, StripeEvent
from fbx_platform.plus import MINIMUM_EVENTS, PRICE_CENTS, count_soon
from fbx_platform.plus_billing import price_id
from fbx_platform.stripe_service import stripe_api

EVENTS = {"customer.subscription.created", "customer.subscription.updated",
          "customer.subscription.deleted", "invoice.paid", "invoice.payment_failed"}
s = get_settings()

def show(ok, text):
    print(("OK     " if ok else "ERRO   ") + text)

def at(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%d/%m %H:%M UTC")

def read(name, call):
    try:
        return json.loads(str(call()))
    except Exception as error:
        show(False, f"{name}: {type(error).__name__}: {re.sub(r'[srp]k_[A-Za-z0-9_*]+', '[chave]', str(error))}")

def owner(key):
    found = re.match(r"[srp]k_(test|live)_51(\w{14})", key or "")
    return found.groups() if found else None

show(s.plus_enabled, "PLUS_ENABLED")
for name in ("stripe_secret_key", "stripe_publishable_key", "stripe_webhook_secret",
             "stripe_plus_month_price_id", "stripe_plus_year_price_id"):
    show(bool(getattr(s, name)), name.upper())
secret, public = owner(s.stripe_secret_key), owner(s.stripe_publishable_key)
if secret and public:
    show(secret == public, "sk_ e pk_ são da mesma conta e do mesmo modo")
else:
    print("?      Não deu para comparar a conta de sk_ e pk_")
with SessionLocal() as db:
    count = count_soon(db)
    show(count >= MINIMUM_EVENTS, f"Eventos que abrem a venda: {count} de {MINIMUM_EVENTS}")
    print(f"       Na base de dados: {db.scalar(select(func.count()).select_from(StripeEvent))} avisos do Stripe,",
          f"{db.scalar(select(func.count()).select_from(PlusSubscription))} assinaturas Plus")

stripe = stripe_api()
if stripe:
    account = read("Conta Stripe", lambda: stripe.Account.retrieve())
    if account:
        show(True, f"Conta Stripe {account['id']}")
    for interval, cents in PRICE_CENTS.items():
        if price_id(interval):
            price = read(f"Preço {interval}", lambda: stripe.Price.retrieve(price_id(interval)))
            if price:
                got = (price["currency"], price["unit_amount"], (price.get("recurring") or {}).get("interval"))
                show(got == ("chf", cents, interval) and price["active"], f"Preço {interval}: {got}")
    hooks = read("Webhooks", lambda: stripe.WebhookEndpoint.list(limit=20))
    if hooks:
        ours = [h for h in hooks["data"] if h["url"].endswith("/v1/webhooks/stripe")]
        show(len(ours) == 1, f"Webhooks para /v1/webhooks/stripe: {len(ours)} (tem de ser 1)")
        for hook in ours:
            missing = set() if "*" in hook["enabled_events"] else EVENTS - set(hook["enabled_events"])
            show(hook["status"] == "enabled" and not missing,
                 f"{hook['url']} {hook['status']} versão={hook['api_version']} eventos em falta={sorted(missing) or 'nenhum'}")
    events = read("Avisos", lambda: stripe.Event.list(limit=20, types=sorted(EVENTS)))
    if events:
        waiting = sum(1 for e in events["data"] if e["pending_webhooks"])
        show(not waiting, f"Avisos recentes por entregar: {waiting} de {len(events['data'])}")
    payments = read("Pagamentos", lambda: stripe.PaymentIntent.list(limit=5))
    print("       Últimos pagamentos no Stripe:")
    for p in (payments or {}).get("data", []):
        error = p.get("last_payment_error") or {}
        print(f"       {at(p['created'])} {p['status']} {error.get('decline_code') or error.get('code') or ''} {error.get('message') or ''}")
PY
echo "--- Erros recentes do Core na compra e no webhook"
docker compose -p "$PROJECT" -f docker-compose.yml -f docker-compose.deploy.yml logs --since 3h --no-log-prefix core 2>&1 \
  | grep -iE 'plus/checkout|webhooks/stripe|stripe.*error' \
  | sed -E 's/([srp]k|whsec)_[A-Za-z0-9_*]+/[chave]/g' | tail -n 20
