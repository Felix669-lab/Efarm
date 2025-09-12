import requests
import base64
from datetime import datetime
from django.conf import settings
from django.http import HttpResponse
import json
from .models import MpesaTransaction

# Your Daraja API credentials from the Safaricom developer portal
MPESA_CONSUMER_KEY = settings.MPESA_CONSUMER_KEY
MPESA_CONSUMER_SECRET = settings.MPESA_CONSUMER_SECRET
MPESA_SHORTCODE = settings.MPESA_SHORTCODE  # The Paybill or Till Number
MPESA_PASSKEY = settings.MPESA_PASSKEY

# Safaricom API URLs (use sandbox URLs for testing, production for live)
MPESA_ACCESS_TOKEN_URL = 'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'
MPESA_STK_PUSH_URL = 'https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest'


def get_access_token():
    """Fetches a new access token from the Safaricom API."""
    try:
        # Combine and encode the consumer key and secret
        auth_string = f"{MPESA_CONSUMER_KEY}:{MPESA_CONSUMER_SECRET}"
        encoded_auth = base64.b64encode(auth_string.encode()).decode('utf-8')

        headers = {'Authorization': f'Basic {encoded_auth}'}
        response = requests.get(MPESA_ACCESS_TOKEN_URL, headers=headers, timeout=30)
        response.raise_for_status()  # Raises an exception for bad status codes (4xx or 5xx)
        return response.json()['access_token']
    except requests.exceptions.RequestException as e:
        print(f"Error fetching access token: {e}")
        return None


def initiate_stk_push(phone_number, amount, order_id):
    """
    Initiates the STK push to the customer's phone.
    Returns (True, response_json) on success, (False, error_message) on failure.
    """
    # Format the phone number to Safaricom's format (254...)
    if phone_number.startswith('0'):
        phone_number = '254' + phone_number[1:]
    elif phone_number.startswith('+'):
        phone_number = phone_number[1:]

    # Get access token
    access_token = get_access_token()
    if not access_token:
        return False, "Could not get access token from M-Pesa."

    # Prepare the request payload
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password_string = f"{MPESA_SHORTCODE}{MPESA_PASSKEY}{timestamp}"
    encoded_password = base64.b64encode(password_string.encode()).decode('utf-8')

    payload = {
        "BusinessShortCode": MPESA_SHORTCODE,
        "Password": encoded_password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",  # Use "CustomerBuyGoodsOnline" for Till Numbers
        "Amount": amount,
        "PartyA": phone_number,
        "PartyB": MPESA_SHORTCODE,
        "PhoneNumber": phone_number,
        "CallBackURL": settings.MPESA_CALLBACK_URL,  # URL Safaricom will call to confirm payment
        "AccountReference": f"ORDER_{order_id}",
        "TransactionDesc": f"Payment for order #{order_id}"
    }

    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.post(MPESA_STK_PUSH_URL, json=payload, headers=headers, timeout=30)
        response_data = response.json()

        # Create a transaction log entry
        transaction_log = MpesaTransaction.objects.create(
            order_id=order_id,
            phone_number=phone_number,
            amount=amount,
            merchant_request_id=response_data.get('MerchantRequestID', ''),
            checkout_request_id=response_data.get('CheckoutRequestID', ''),
        )

        if 'ResponseCode' in response_data and response_data['ResponseCode'] == '0':
            # Request was accepted successfully
            return True, response_data
        else:
            # Request failed
            error_message = response_data.get('errorMessage', 'Unknown STK push error')
            transaction_log.result_description = error_message
            transaction_log.save()
            return False, error_message

    except requests.exceptions.RequestException as e:
        return False, f"Network error during STK push: {e}"
    except json.JSONDecodeError as e:
        return False, f"Invalid JSON response from M-Pesa: {e}"