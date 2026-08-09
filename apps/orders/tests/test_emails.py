from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse

from apps.orders.models import Order
from apps.products.models import Category, Product


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Email Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Product', category=category, price=Decimal('25.00'),
        stock_quantity=10, is_active=True,
    )


@pytest.mark.django_db
def test_checkout_sends_confirmation_email(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe',
        'customer_email': 'jane@example.com',
        'customer_phone': '+123456789',
        'shipping_address': '123 Main St',
        'payment_method': 'cash_on_delivery',
    })

    assert len(mail.outbox) == 1
    sent = mail.outbox[0]
    assert sent.to == ['jane@example.com']
    order = Order.objects.get(customer_email='jane@example.com')
    assert order.order_number in sent.subject
    assert 'Test Product' in sent.body


@pytest.mark.django_db
def test_cancel_order_sends_cancellation_email(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('100.00'), delivery_fee=Decimal('0.00'),
        total=Decimal('100.00'), status='pending',
    )
    client.post(reverse('orders:order_cancel', args=[order.order_number]), {'email': 'a@example.com'})

    assert len(mail.outbox) == 1
    sent = mail.outbox[0]
    assert sent.to == ['a@example.com']
    assert 'Cancelled' in sent.subject
    assert '95.00' in sent.body


@pytest.mark.django_db
def test_dashboard_status_update_sends_email(client, superuser_exists):
    admin = User.objects.get(username='admin')
    client.force_login(admin)
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    client.post(reverse('dashboard:order_detail', args=[order.pk]), {'status': 'shipped'})

    assert len(mail.outbox) == 1
    sent = mail.outbox[0]
    assert sent.to == ['a@example.com']
    assert 'Shipped' in sent.body


@pytest.mark.django_db
def test_invalid_status_update_does_not_send_email(client, superuser_exists):
    admin = User.objects.get(username='admin')
    client.force_login(admin)
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    client.post(reverse('dashboard:order_detail', args=[order.pk]), {'status': 'not-a-real-status'})

    assert len(mail.outbox) == 0
