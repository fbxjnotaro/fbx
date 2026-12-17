import os
import stripe
from typing import Optional, Dict, Union, List

#from stripe import PaymentIntent
from stripe.api_resources import issuing, customer, payment_intent
from stripe import PaymentIntent
from stripe.error import StripeError

from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import JSONResponse

from pydantic import BaseModel

from controller.payment import generate_response

router = APIRouter(
    prefix = "/index",
    tags = ['Index']
)


stripe.api_key = 'your_stripe_secret_key_here'

class PaymentIntent(BaseModel):
    status: str
    client_secret: Optional[str] = None

@router.post("/payment-intent")
async def create_payment_intent():
    intent = stripe.PaymentIntent.create(
        amount=1099,
        currency='usd',
        # Verify your integration in this guide by including this parameter
        metadata={'integration_check': 'accept_a_payment'},
    )
    response = generate_response(intent)
    return stripe.PaymentIntent(status=response["status"], client_secret=response.get("client_secret"))


# Replace if using a different env file or config.
stripe_publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY', '')
stripe_secret_key = os.getenv('STRIPE_SECRET_KEY', '')
stripe_webhook_secret = os.getenv('STRIPE_WEBHOOK_SECRET', '')

item_id_to_price = {
    'id-1': 1400,
    'id-2': 2000,
    'id-3': 3000,
    'id-4': 4000,
    'id-5': 5000,
}

def calculate_order_amount(item_ids: List[str] = ['id-1']) -> int:
    total = sum([item_id_to_price[id] for id in item_ids])
    return total


def get_keys(payment_method: Optional[str] = None) -> Dict[str, Union[str, None]]:
    secret_key = stripe_secret_key
    publishable_key = stripe_publishable_key

    if payment_method == 'grabpay' or payment_method == 'fpx':
        publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY_MY', '')
        secret_key = os.getenv('STRIPE_SECRET_KEY_MY', '')
    elif payment_method == 'au_becs_debit':
        publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY_AU', '')
        secret_key = os.getenv('STRIPE_SECRET_KEY_AU', '')
    elif payment_method == 'oxxo':
        publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY_MX', '')
        secret_key = os.getenv('STRIPE_SECRET_KEY_MX', '')
    elif payment_method == 'wechat_pay':
        publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY_WECHAT', '')
        secret_key = os.getenv('STRIPE_SECRET_KEY_WECHAT', '')

    return {'secret_key': secret_key, 'publishable_key': publishable_key}

@router.post("/calculate_order_amount")
async def calculate_order_amount(item_ids: List[str] = ['id-1']):
    total = calculate_order_amount(item_ids)
    return {"total": total}


@router.post("/generate_response")
async def generate_response(payment_intent: stripe.PaymentIntent):
    response = generate_response(payment_intent)
    return response

@router.get('/stripe-key')
async def get_stripe_key(payment_method: str = None):
    keys = get_keys(payment_method)
    return {'publishableKey': keys['publishable_key']}

@router.post('/create-payment-intent')
async def create_payment_intent(itemIds: list[str]):
    try:
        # Create a PaymentIntent with the order amount and currency
        intent = stripe.PaymentIntent.create(
            amount=calculate_order_amount(itemIds),
            currency='usd',
        )

        # Send the PaymentIntent client secret to the client.
        return {'client_secret': intent.client_secret}
    except stripe.error.CardError as e:
        # Handle "card declined" errors
        return Response(content={'error': str(e)}, status_code=400)

# Route to create a PaymentIntent
@router.post("/create-payment-intent")
async def create_payment_intent(request: Request):
    try:
        data = await request.json()

        email = data.get("email")
        items = data.get("items", [])
        currency = data.get("currency")
        request_three_d_secure = data.get("request_three_d_secure", "automatic")
        payment_method_types = data.get("payment_method_types", [])
        client = data.get("client", "ios")
        amount = data.get("amount")

        secret_key = get_keys(payment_method_types[0])["secret_key"]
        # stripe = Stripe(secret_key, api_version="2022-08-01")

        if amount is None:
            return JSONResponse(status_code=400, content={"error": "Amount is required", "message": "Amount is required"})

        customer = await stripe.Customer.create(email=email)

        # Create a PaymentIntent with the order amount and currency.
        params = {
            "amount": amount,
            "currency": currency,
            "customer": customer.id,
            "payment_method_options": {
                "card": {"request_three_d_secure": request_three_d_secure},
                "sofort": {"preferred_language": "en"},
                "wechat_pay": {"app_id": "wx65907d6307c3827d", "client": client},
            },
            "payment_method_types": payment_method_types,
        }

        payment_intent: PaymentIntent = await stripe.payment_intents.create(params)

        return {
            "clientSecret": payment_intent.client_secret,
            "message": "Please use this Client Secret in Stripe Package to Complete Purchase",
        }
    except StripeError as e:
        return

@router.post('/create-payment-intent-with-payment-method')
async def create_payment_intent_with_payment_method(
        items: List[str],
        currency: str,
        request_three_d_secure: str = 'automatic',
        email: str = ''
) -> dict:
    try:
        customers = stripe.Customer.list(email=email)
        if not customers.data:
            return {'error': 'There is no associated customer object to the provided e-mail'}

        customer = customers.data[0]

        payment_methods = stripe.PaymentMethod.list(customer=customer.id, type='card')
        if not payment_methods.data:
            return {"error": f"There is no associated payment method to the provided customer's e-mail"}

        payment_method = payment_methods.data[0]

        params = {
            'amount': calculate_order_amount(items),
            'currency': currency,
            'payment_method_options': {
                'card': {
                    'request_three_d_secure': request_three_d_secure
                }
            },
            'payment_method': payment_method.id,
            'customer': customer.id
        }

        payment_intent: PaymentIntent = stripe.PaymentIntent.create(**params)

        return {
            'clientSecret': payment_intent.client_secret,
            'paymentMethodId': payment_method.id
        }
    except StripeError as e:
        return {'error': str(e)}

@router.post("/pay-without-webhooks")
async def pay_without_webhooks(
    request: Request,
    paymentMethodId: Optional[str] = None,
    paymentIntentId: Optional[str] = None,
    items: List[str] = None,
    currency: str = "",
    useStripeSdk: bool = True,
    cvcToken: Optional[str] = None,
    email: Optional[str] = None
) -> JSONResponse:
    orderAmount = calculate_order_amount(items)
    secret_key = get_keys()["secret_key"]
    stripe = Stripe(secret_key, api_version="2022-08-01")

    try:
        if cvcToken and email:
            customers = stripe.customers.list(email=email)["data"]
            if not customers:
                return JSONResponse(content={"error": "There is no associated customer object to the provided e-mail"})
            payment_methods = stripe.payment_methods.list(customer=customers[0]["id"], type="card")["data"]
            if not payment_methods:
                return JSONResponse(content={"error": f"There is no associated payment method to the provided customer's e-mail"})
            params = {
                "amount": orderAmount,
                "confirm": True,
                "confirmation_method": "manual",
                "currency": currency,
                "payment_method": payment_methods[0]["id"],
                "payment_method_options": {
                    "card": {
                        "cvc_token": cvcToken
                    }
                },
                "use_stripe_sdk": useStripeSdk,
                "customer": customers[0]["id"]
            }
            intent = stripe.payment_intents.create(**params)
            return generate_response(intent)
        elif paymentMethodId:
            params = {
                "amount": orderAmount,
                "confirm": True,
                "confirmation_method": "manual",
                "currency": currency,
                "payment_method": paymentMethodId,
                "use_stripe_sdk": useStripeSdk
            }
            intent = stripe.payment_intents.create(**params)
            return generate_response(intent)
        elif paymentIntentId:
            intent = stripe.payment_intents.confirm(paymentIntentId)
            return generate_response(intent)
        return Response(status_code=400)
    except Exception as e:
        return JSONResponse(content={"error": str(e)})

class SetupIntentPayload(BaseModel):
    email: str
    payment_method_types: List[str] = []

@router.post('/create-setup-intent')
async def create_setup_intent(payload: SetupIntentPayload):
    secret_key = get_keys(payload.payment_method_types[0])['secret_key']

    stripe.api_key = secret_key
    stripe.api_version = '2022-08-01'

    customer = stripe.Customer.create(email=payload.email)

    payPalIntentPayload = {
        "return_url": "https://example.com/setup/complete",
        "payment_method_options": {"paypal": {"currency": "eur"}},
        "payment_method_data": {"type": "paypal"},
        "mandate_data": {
            "customer_acceptance": {
                "type": "online",
                "online": {
                    "ip_address": "",
                    "user_agent": ""
                }
            }
        },
        "confirm": True
    }

    setup_intent_payload = {
        **{"customer": customer.id, "payment_method_types": payload.payment_method_types},
        **(payPalIntentPayload if 'paypal' in payload.payment_method_types else {})
    }

    setup_intent = stripe.SetupIntent.create(**setup_intent_payload)

    # Send publishable key and SetupIntent details to client
    return {
        "publishableKey": os.environ["STRIPE_PUBLISHABLE_KEY"],
        "clientSecret": setup_intent.client_secret
    }

@router.post("/webhook")
async def handle_webhook(response: Response, payload: bytes = None, sig_header: str = "Header(...)"):
    # Verify the webhook signature and retrieve the event
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, stripe_webhook_secret)
    except ValueError as e:
        print("⚠️  Webhook signature verification failed.")
        return Response(status_code=400)
    except stripe.error.SignatureVerificationError as e:
        print("⚠️  Webhook signature verification failed.")
        return Response(status_code=400)

    # Extract the data from the event.
    data = event['data']
    event_type = event['type']

    if event_type == 'payment_intent.succeeded':
        # Cast the event into a PaymentIntent to make use of the types.
        payment_intent = data['object']
        print(f"🔔  Webhook received: {payment_intent['object']} {payment_intent['status']}!")
        print('💰 Payment captured!')

    if event_type == 'payment_intent.payment_failed':
        # Cast the event into a PaymentIntent to make use of the types.
        payment_intent = data['object']
        print(f"🔔  Webhook received: {payment_intent['object']} {payment_intent['status']}!")
        print('❌ Payment failed.')

    if event_type == 'setup_intent.setup_failed':
        print("🔔  A SetupIntent has failed to setup a PaymentMethod.")

    if event_type == 'setup_intent.succeeded':
        print("🔔  A SetupIntent has successfully setup a PaymentMethod for future use.")

    if event_type == 'setup_intent.created':
        setup_intent = data['object']
        print(f"🔔  A new SetupIntent is created. {setup_intent['id']}")

    return Response(status_code=200)

# Define request and response models
class ChargeCardRequest(BaseModel):
    email: str

class ChargeCardResponse(BaseModel):
    succeeded: bool
    client_secret: Optional[str] = None
    error: Optional[str] = None
    payment_method: Optional[str] = None
    publicKey: Optional[str] = None
    amount: Optional[int] = None
    card: Optional[dict] = None

# Define endpoint to charge a saved card
@router.post('/charge-card-off-session')
async def charge_card_off_session(request: ChargeCardRequest):
    try:
        # Set up Stripe client
        secret_key = get_keys()['secret_key']
        stripe = Stripe(secret_key, api_version='2022-08-01', typescript=True)

        # You need to attach the PaymentMethod to a Customer in order to reuse
        # Since we are using test cards, create a new Customer here
        # You would do this in your payment flow that saves cards
        customers = await stripe.customers.list(email=request.email)

        if len(customers.data) == 0:
            raise HTTPException(status_code=400, detail="Customer not found")

        # List the customer's payment methods to find one to charge
        payment_methods = await stripe.payment_methods.list(
            customer=customers.data[0].id,
            type='card',
        )

        if len(payment_methods.data) == 0:
            raise HTTPException(status_code=400, detail="No saved cards found")

        # Create and confirm a PaymentIntent with the order amount, currency,
        # Customer and PaymentMethod ID
        payment_intent = await stripe.payment_intents.create(
            amount=calculate_order_amount(),
            currency='usd',
            payment_method=payment_methods.data[0].id,
            customer=customers.data[0].id,
            off_session=True,
            confirm=True,
        )

        # Return success response
        return ChargeCardResponse(
            succeeded=True,
            client_secret=payment_intent.client_secret,
            publicKey=stripe_publishable_key,
        )

    except stripe.error.CardError as e:
        # The card was declined for other reasons (e.g. insufficient funds)
        # Bring the customer back on-session to ask them for a new payment method
        raise HTTPException(status_code=400, detail=e.code)

    except stripe.error.AuthenticationError as e:
        # Bring the customer back on-session to authenticate the purchase
        # You can do this by sending an email or app notification to let them know
        # the off-session purchase failed
        # Use the PM ID and client_secret to authenticate the purchase
        # without asking your customers to re-enter their details
        raise HTTPException(
            status_code=400,
            detail={
                "error": "authentication_required",
                "paymentMethod": e.payment_method.id,
                "clientSecret": e.payment_intent.client_secret,
                "publicKey": stripe_publishable_key,
                "amount": calculate_order_amount(),
                "card": {
                    "brand": e.payment_method.card.brand,
                    "last4": e.payment_method.card.last4,
                }
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Unknown error occurred",
                "message": e,
            }
        )

@router.post('/payment-sheet')
async def payment_sheet():
    secret_key = get_keys()["secret_key"]
    stripe.api_key = secret_key
    customers = stripe.Customer.list()
    customer = customers.data[0]

    if not customer:
        return {"error": "You have no customer created"}

    ephemeral_key = stripe.EphemeralKey.create(
        customer=customer.id,
        api_version='2022-08-01'
    )

    payment_intent = stripe.PaymentIntent.create(
        amount=5099,
        currency='usd',
        customer=customer.id,
        shipping={
            'name': 'Jane Doe',
            'address': {
                'state': 'Texas',
                'city': 'Houston',
                'line1': '1459  Circle Drive',
                'postal_code': '77063',
                'country': 'US',
            },
        },
        payment_method_types=[
            'card',
            # 'ideal',
            # 'sepa_debit',
            # 'sofort',
            # 'bancontact',
            # 'p24',
            # 'giropay',
            # 'eps',
            # 'afterpay_clearpay',
            # 'klarna',
            # 'us_bank_account',
        ]
    )

    return {
        "paymentIntent": payment_intent.client_secret,
        "ephemeralKey": ephemeral_key.secret,
        "customer": customer.id,
    }

@router.post('/payment-sheet-subscription')
async def payment_sheet_subscription() -> Dict[str, str]:
    # secret_key = get_keys()['secret_key']

    # stripe = Stripe(secret_key, api_version='2022-08-01', typescript=True)

    customers = await stripe.Customer.list()

    # Here, we're getting latest customer only for example purposes.
    customer = customers.data[0]

    if not customer:
        return {"error": "You have no customer created"}

    ephemeral_key = await stripe.ephemeral_keys.create(
        {"customer": customer.id},
        api_version="2022-08-01"
    )

    subscription = await stripe.subscriptions.create(
        customer=customer.id,
        items=[{"price": "price_1L3hcFLu5o3P18Zp9GDQEnqe"}],
        trial_period_days=3
    )

    if isinstance(subscription.pending_setup_intent, str):
        setup_intent = await stripe.setup_intents.retrieve(subscription.pending_setup_intent)
        return {
            "setupIntent": setup_intent.client_secret,
            "ephemeralKey": ephemeral_key.secret,
            "customer": customer.id
        }
    else:
        raise ValueError("Expected response type string, but received: " + str(type(subscription.pending_setup_intent)))

@router.post('/ephemeral-key')
async def create_ephemeral_key(request: Request) -> JSONResponse:
    req_body: Dict[str, str] = await request.json()

    key = stripe.ephemeral_keys.create(
        {"issuing_card": req_body["issuingCardId"]},
        api_version=req_body["apiVersion"]
    )

    return JSONResponse(content=key)

@router.post('/issuing-card-details')
async def issuing_card_details(req: dict):
    secret_key = get_keys()['secret_key']
    stripe = stripe = stripe.StripeClient(api_key=secret_key, api_version=req['apiVersion'])

    try:
        card = await issuing.Card.retrieve(req['id'], stripe_account=req.get('stripe_account'))
    except stripe.error.InvalidRequestError as e:
        raise HTTPException(status_code=404, detail=str(e))

    if not card:
        raise HTTPException(status_code=404, detail='No card with that ID exists.')

    return card.to_dict()

# define your route
@router.post("/financial-connections-sheet")
async def financial_connections_sheet():
    # secret_key = get_keys()['secret_key']
    # stripe = Stripe(secret_key, api_version="2022-08-01", typescript=True)

    account = await stripe.Account.create(
        country="US",
        type="custom",
        capabilities={
            "card_payments": {"requested": True},
            "transfers": {"requested": True},
        },
    )

    session = await stripe.financial_connections.sessions.create(
        account_holder={"type": "account", "account": account.id},
        filters={"countries": ["US"]},
        permissions=["ownership", "payment_method"],
    )

    return {"clientSecret": session.client_secret}

@router.get("/")
async def root():
    return {"message": "Server INDEX is running"}