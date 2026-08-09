import json
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.core.models import SiteSettings
from apps.orders.models import Order
from apps.products.models import Category, Product


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Payment Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Product', category=category, price=Decimal('100.00'),
        stock_quantity=10, is_active=True,
    )


@pytest.fixture
def mpesa_settings(settings):
    settings.MPESA_CONSUMER_KEY = 'test-key'
    settings.MPESA_CONSUMER_SECRET = 'test-secret'
    settings.MPESA_SHORTCODE = '174379'
    settings.MPESA_PASSKEY = 'test-passkey'
    settings.MPESA_CALLBACK_URL = 'https://example.com/orders/mpesa/callback/'
    return settings


@pytest.mark.django_db
def test_checkout_defaults_to_cash_on_delivery_when_mpesa_disabled(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe', 'customer_email': 'jane@example.com',
        'customer_phone': '+123456789', 'shipping_address': '123 Main St',
        'payment_method': 'mpesa',  # should be ignored/rejected since mpesa isn't available
    })
    order = Order.objects.filter(customer_email='jane@example.com').first()
    assert order is not None
    assert order.payment_method == 'cash_on_delivery'
    assert response.status_code == 302
    assert response.url == reverse('orders:order_confirmation', args=[order.order_number])


@pytest.mark.django_db
def test_checkout_page_shows_mpesa_option_when_enabled_and_configured(client, superuser_exists, product, mpesa_settings):
    SiteSettings.load()
    settings_obj = SiteSettings.load()
    settings_obj.mpesa_enabled = True
    settings_obj.save()

    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.get(reverse('orders:checkout'))
    assert b'mpesa' in response.content.lower() or b'M-Pesa' in response.content


@pytest.mark.django_db
def test_checkout_page_hides_mpesa_option_when_disabled(client, superuser_exists, product, mpesa_settings):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.get(reverse('orders:checkout'))
    content = response.content.decode()
    assert 'value="mpesa"' not in content


@patch('apps.orders.views.MpesaClient.stk_push')
@pytest.mark.django_db
def test_checkout_with_mpesa_initiates_stk_push_and_redirects_to_payment_pending(
    mock_stk_push, client, superuser_exists, product, mpesa_settings,
):
    settings_obj = SiteSettings.load()
    settings_obj.mpesa_enabled = True
    settings_obj.save()
    mock_stk_push.return_value = {
        'CheckoutRequestID': 'ws_CO_TEST123',
        'ResponseCode': '0',
    }

    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe', 'customer_email': 'jane@example.com',
        'customer_phone': '0712345678', 'shipping_address': '123 Main St',
        'payment_method': 'mpesa',
    })

    order = Order.objects.get(customer_email='jane@example.com')
    assert order.payment_method == 'mpesa'
    assert order.mpesa_checkout_request_id == 'ws_CO_TEST123'
    assert order.payment_status == 'pending'
    assert response.status_code == 302
    assert response.url == reverse('orders:payment_pending', args=[order.order_number])

    mock_stk_push.assert_called_once()
    call_kwargs = mock_stk_push.call_args.kwargs
    assert call_kwargs['phone_number'] == '254712345678'


@patch('apps.orders.views.MpesaClient.stk_push', side_effect=Exception('network error'))
@pytest.mark.django_db
def test_checkout_with_mpesa_failure_falls_back_gracefully(
    mock_stk_push, client, superuser_exists, product, mpesa_settings,
):
    settings_obj = SiteSettings.load()
    settings_obj.mpesa_enabled = True
    settings_obj.save()

    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe', 'customer_email': 'jane@example.com',
        'customer_phone': '0712345678', 'shipping_address': '123 Main St',
        'payment_method': 'mpesa',
    })

    order = Order.objects.get(customer_email='jane@example.com')
    assert order.payment_status == 'failed'
    assert response.status_code == 302
    assert response.url == reverse('orders:order_confirmation', args=[order.order_number])


@pytest.mark.django_db
def test_payment_pending_page_loads(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'),
        total=Decimal('2'), payment_method='mpesa',
    )
    response = client.get(reverse('orders:payment_pending', args=[order.order_number]))
    assert response.status_code == 200


@pytest.mark.django_db
def test_payment_status_endpoint_returns_json(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'),
        total=Decimal('2'), payment_method='mpesa', payment_status='pending',
    )
    response = client.get(reverse('orders:payment_status', args=[order.order_number]))
    assert response.status_code == 200
    assert response.json()['payment_status'] == 'pending'


@pytest.mark.django_db
def test_mpesa_callback_marks_order_paid(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('100'), delivery_fee=Decimal('0'),
        total=Decimal('100'), payment_method='mpesa', payment_status='pending',
        mpesa_checkout_request_id='ws_CO_TEST456',
    )
    callback_payload = {
        'Body': {
            'stkCallback': {
                'MerchantRequestID': '123-456',
                'CheckoutRequestID': 'ws_CO_TEST456',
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
    response = client.post(
        reverse('orders:mpesa_callback'),
        data=json.dumps(callback_payload),
        content_type='application/json',
    )
    assert response.status_code == 200
    order.refresh_from_db()
    assert order.payment_status == 'paid'
    assert order.mpesa_receipt_number == 'NLJ7RT61SV'


@pytest.mark.django_db
def test_mpesa_callback_marks_order_failed_on_cancellation(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('100'), delivery_fee=Decimal('0'),
        total=Decimal('100'), payment_method='mpesa', payment_status='pending',
        mpesa_checkout_request_id='ws_CO_TEST789',
    )
    callback_payload = {
        'Body': {
            'stkCallback': {
                'MerchantRequestID': '123-456',
                'CheckoutRequestID': 'ws_CO_TEST789',
                'ResultCode': 1032,
                'ResultDesc': 'Request cancelled by user',
            },
        },
    }
    response = client.post(
        reverse('orders:mpesa_callback'),
        data=json.dumps(callback_payload),
        content_type='application/json',
    )
    assert response.status_code == 200
    order.refresh_from_db()
    assert order.payment_status == 'failed'


@pytest.mark.django_db
def test_mpesa_callback_unknown_checkout_id_does_not_error(client, superuser_exists):
    callback_payload = {
        'Body': {
            'stkCallback': {
                'CheckoutRequestID': 'does-not-exist',
                'ResultCode': 0,
            },
        },
    }
    response = client.post(
        reverse('orders:mpesa_callback'),
        data=json.dumps(callback_payload),
        content_type='application/json',
    )
    assert response.status_code == 200
