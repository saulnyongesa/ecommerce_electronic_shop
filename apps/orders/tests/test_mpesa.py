from unittest.mock import MagicMock, patch

import pytest

from apps.orders.mpesa import MpesaClient, MpesaConfigurationError


@pytest.fixture
def configured_settings(settings):
    settings.MPESA_ENVIRONMENT = 'sandbox'
    settings.MPESA_CONSUMER_KEY = 'test-key'
    settings.MPESA_CONSUMER_SECRET = 'test-secret'
    settings.MPESA_SHORTCODE = '174379'
    settings.MPESA_PASSKEY = 'test-passkey'
    settings.MPESA_CALLBACK_URL = 'https://example.com/orders/mpesa/callback/'
    return settings


def test_is_configured_true_when_all_env_vars_set(configured_settings):
    client = MpesaClient()
    assert client.is_configured() is True


def test_is_configured_false_when_missing_a_value(settings):
    settings.MPESA_CONSUMER_KEY = ''
    settings.MPESA_CONSUMER_SECRET = 'x'
    settings.MPESA_SHORTCODE = 'x'
    settings.MPESA_PASSKEY = 'x'
    settings.MPESA_CALLBACK_URL = 'x'
    client = MpesaClient()
    assert client.is_configured() is False


def test_uses_sandbox_base_url_by_default(configured_settings):
    client = MpesaClient()
    assert client.base_url == 'https://sandbox.safaricom.co.ke'


def test_uses_production_base_url_when_set(configured_settings, settings):
    settings.MPESA_ENVIRONMENT = 'production'
    client = MpesaClient()
    assert client.base_url == 'https://api.safaricom.co.ke'


def test_stk_push_raises_when_not_configured(settings):
    settings.MPESA_CONSUMER_KEY = ''
    settings.MPESA_CONSUMER_SECRET = ''
    settings.MPESA_SHORTCODE = ''
    settings.MPESA_PASSKEY = ''
    settings.MPESA_CALLBACK_URL = ''
    client = MpesaClient()
    with pytest.raises(MpesaConfigurationError):
        client.stk_push('254712345678', 100, 'ORD-TEST', 'Test order')


@patch('apps.orders.mpesa.requests.post')
@patch('apps.orders.mpesa.requests.get')
def test_stk_push_sends_correct_payload(mock_get, mock_post, configured_settings):
    mock_get.return_value = MagicMock(
        status_code=200,
        json=lambda: {'access_token': 'fake-token', 'expires_in': '3599'},
    )
    mock_get.return_value.raise_for_status = MagicMock()
    mock_post.return_value = MagicMock(
        status_code=200,
        json=lambda: {
            'MerchantRequestID': '123-456',
            'CheckoutRequestID': 'ws_CO_123456789',
            'ResponseCode': '0',
            'ResponseDescription': 'Success. Request accepted for processing',
            'CustomerMessage': 'Success. Request accepted for processing',
        },
    )
    mock_post.return_value.raise_for_status = MagicMock()

    client = MpesaClient()
    result = client.stk_push('254712345678', 100, 'ORD-TEST', 'Test order')

    assert result['CheckoutRequestID'] == 'ws_CO_123456789'

    post_kwargs = mock_post.call_args
    payload = post_kwargs.kwargs['json']
    assert payload['BusinessShortCode'] == '174379'
    assert payload['Amount'] == 100
    assert payload['PartyA'] == '254712345678'
    assert payload['PhoneNumber'] == '254712345678'
    assert payload['CallBackURL'] == 'https://example.com/orders/mpesa/callback/'
    assert payload['AccountReference'] == 'ORD-TEST'
    assert 'Authorization' in post_kwargs.kwargs['headers']
    assert post_kwargs.kwargs['headers']['Authorization'] == 'Bearer fake-token'


@patch('apps.orders.mpesa.requests.get')
def test_get_access_token_uses_basic_auth(mock_get, configured_settings):
    mock_get.return_value = MagicMock(
        status_code=200,
        json=lambda: {'access_token': 'fake-token', 'expires_in': '3599'},
    )
    mock_get.return_value.raise_for_status = MagicMock()

    client = MpesaClient()
    token = client._get_access_token()

    assert token == 'fake-token'
    call_kwargs = mock_get.call_args.kwargs
    assert call_kwargs['headers']['Authorization'].startswith('Basic ')


def test_parse_callback_extracts_success_fields():
    payload = {
        'Body': {
            'stkCallback': {
                'MerchantRequestID': '123-456',
                'CheckoutRequestID': 'ws_CO_123456789',
                'ResultCode': 0,
                'ResultDesc': 'The service request is processed successfully.',
                'CallbackMetadata': {
                    'Item': [
                        {'Name': 'Amount', 'Value': 100.0},
                        {'Name': 'MpesaReceiptNumber', 'Value': 'NLJ7RT61SV'},
                        {'Name': 'TransactionDate', 'Value': 20191122063845},
                        {'Name': 'PhoneNumber', 'Value': 254712345678},
                    ],
                },
            },
        },
    }
    result = MpesaClient.parse_callback(payload)
    assert result['checkout_request_id'] == 'ws_CO_123456789'
    assert result['success'] is True
    assert result['receipt_number'] == 'NLJ7RT61SV'
    assert result['amount'] == 100.0


def test_parse_callback_extracts_failure_without_metadata():
    payload = {
        'Body': {
            'stkCallback': {
                'MerchantRequestID': '123-456',
                'CheckoutRequestID': 'ws_CO_123456789',
                'ResultCode': 1032,
                'ResultDesc': 'Request cancelled by user',
            },
        },
    }
    result = MpesaClient.parse_callback(payload)
    assert result['checkout_request_id'] == 'ws_CO_123456789'
    assert result['success'] is False
    assert result['receipt_number'] is None
