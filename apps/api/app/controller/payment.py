from stripe import PaymentIntent

def generate_response(intent: PaymentIntent) -> dict:
    # Generate a response based on the intent's status
    if intent.status == 'requires_action':
        # Card requires authentication
        return {
            'clientSecret': intent.client_secret,
            'requiresAction': True,
            'status': intent.status,
        }
    elif intent.status == 'requires_payment_method':
        # Card was not properly authenticated, suggest a new payment method
        return {
            'error': 'Your card was denied, please provide a new payment method',
        }
    elif intent.status == 'succeeded':
        # Payment is complete, authentication not required
        # To cancel the payment after capture you will need to issue a Refund (https://stripe.com/docs/api/refunds).
        print('💰 Payment received!')
        return {
            'clientSecret': intent.client_secret,
            'status': intent.status,
        }
    else:
        return {'error': 'Failed'}

