import base64
import datetime

import requests
from django.conf import settings

SANDBOX_BASE_URL = 'https://sandbox.safaricom.co.ke'
PRODUCTION_BASE_URL = 'https://api.safaricom.co.ke'

REQUEST_TIMEOUT_SECONDS = 15


class MpesaConfigurationError(Exception):
    """Raised when an M-Pesa API call is attempted without all required
    env-provided credentials set."""


def normalize_phone_number(phone):
    """Converts common Kenyan phone formats (0712345678, +254712345678,
    712345678) into the 2547XXXXXXXX / 2541XXXXXXXX shape Daraja requires."""
    digits = ''.join(ch for ch in phone if ch.isdigit())
    if digits.startswith('254'):
        return digits
    if digits.startswith('0') and len(digits) == 10:
        return '254' + digits[1:]
    if len(digits) == 9:
        return '254' + digits
    return digits


class MpesaClient:
    def __init__(self):
        self.environment = settings.MPESA_ENVIRONMENT
        self.consumer_key = settings.MPESA_CONSUMER_KEY
        self.consumer_secret = settings.MPESA_CONSUMER_SECRET
        self.shortcode = settings.MPESA_SHORTCODE
        self.passkey = settings.MPESA_PASSKEY
        self.callback_url = settings.MPESA_CALLBACK_URL
        self.base_url = PRODUCTION_BASE_URL if self.environment == 'production' else SANDBOX_BASE_URL

    def is_configured(self):
        return all([
            self.consumer_key, self.consumer_secret, self.shortcode,
            self.passkey, self.callback_url,
        ])

    def _require_configured(self):
        if not self.is_configured():
            raise MpesaConfigurationError(
                'M-Pesa credentials are not fully configured. Set MPESA_CONSUMER_KEY, '
                'MPESA_CONSUMER_SECRET, MPESA_SHORTCODE, MPESA_PASSKEY, and MPESA_CALLBACK_URL.'
            )

    def _get_access_token(self):
        self._require_configured()
        credentials = f'{self.consumer_key}:{self.consumer_secret}'
        encoded = base64.b64encode(credentials.encode()).decode()
        response = requests.get(
            f'{self.base_url}/oauth/v1/generate?grant_type=client_credentials',
            headers={'Authorization': f'Basic {encoded}'},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()['access_token']

    def _generate_password(self, timestamp):
        raw = f'{self.shortcode}{self.passkey}{timestamp}'
        return base64.b64encode(raw.encode()).decode()

    def stk_push(self, phone_number, amount, account_reference, transaction_desc):
        """Initiates a Lipa na M-Pesa Online (STK Push) payment request.

        Returns the Daraja API's response dict, containing
        CheckoutRequestID -- the key used to match the later async
        callback back to this specific payment attempt.
        """
        self._require_configured()
        token = self._get_access_token()
        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        password = self._generate_password(timestamp)

        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': int(amount),
            'PartyA': phone_number,
            'PartyB': self.shortcode,
            'PhoneNumber': phone_number,
            'CallBackURL': self.callback_url,
            'AccountReference': account_reference,
            'TransactionDesc': transaction_desc,
        }
        response = requests.post(
            f'{self.base_url}/mpesa/stkpush/v1/processrequest',
            json=payload,
            headers={'Authorization': f'Bearer {token}'},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()

    @staticmethod
    def parse_callback(payload):
        """Parses a Daraja STK Push callback POST body into a flat dict.

        ResultCode 0 means success; any other value (including cancellation
        or timeout) means the payment did not complete.
        """
        stk_callback = payload.get('Body', {}).get('stkCallback', {})
        result_code = stk_callback.get('ResultCode')
        success = result_code == 0

        receipt_number = None
        amount = None
        transaction_date = None
        phone_number = None

        if success:
            items = stk_callback.get('CallbackMetadata', {}).get('Item', [])
            values = {item.get('Name'): item.get('Value') for item in items}
            receipt_number = values.get('MpesaReceiptNumber')
            amount = values.get('Amount')
            transaction_date = values.get('TransactionDate')
            phone_number = values.get('PhoneNumber')

        return {
            'checkout_request_id': stk_callback.get('CheckoutRequestID'),
            'merchant_request_id': stk_callback.get('MerchantRequestID'),
            'success': success,
            'result_desc': stk_callback.get('ResultDesc'),
            'receipt_number': receipt_number,
            'amount': amount,
            'transaction_date': transaction_date,
            'phone_number': phone_number,
        }
