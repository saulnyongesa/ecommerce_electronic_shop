from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.orders.models import CartItem, DeliveryLocation, Order, OrderItem
from apps.products.models import Category, Product


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Order Views Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Product', category=category, price=Decimal('25.00'),
        stock_quantity=10, is_active=True,
    )


@pytest.mark.django_db
def test_add_to_cart_creates_cart_item(client, superuser_exists, product):
    response = client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 2})
    assert response.status_code == 302
    assert CartItem.objects.filter(product=product, quantity=2).exists()


@pytest.mark.django_db
def test_add_to_cart_twice_increments_quantity(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 2})
    item = CartItem.objects.get(product=product)
    assert item.quantity == 3


@pytest.mark.django_db
def test_cart_detail_shows_added_product(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.get(reverse('orders:cart_detail'))
    assert response.status_code == 200
    assert b'Test Product' in response.content


@pytest.mark.django_db
def test_remove_from_cart(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    item = CartItem.objects.get(product=product)
    client.post(reverse('orders:remove_from_cart', args=[item.pk]))
    assert not CartItem.objects.filter(pk=item.pk).exists()


@pytest.mark.django_db
def test_checkout_creates_order_and_clears_cart(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 2})
    response = client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe',
        'customer_email': 'jane@example.com',
        'customer_phone': '+123456789',
        'shipping_address': '123 Main St',
        'payment_method': 'cash_on_delivery',
    })
    assert response.status_code == 302
    order = Order.objects.get(customer_email='jane@example.com')
    assert order.subtotal == Decimal('50.00')
    assert order.total == order.subtotal + order.delivery_fee
    assert OrderItem.objects.filter(order=order, product=product, quantity=2).exists()
    assert CartItem.objects.count() == 0


@pytest.mark.django_db
def test_checkout_with_listed_delivery_location_sets_fee(client, superuser_exists, product):
    location = DeliveryLocation.objects.create(name='Nairobi CBD', fee=Decimal('3.50'))
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe', 'customer_email': 'jane-loc@example.com',
        'customer_phone': '+123456789', 'shipping_address': '123 Main St',
        'payment_method': 'cash_on_delivery', 'delivery_location': location.pk,
    })
    order = Order.objects.get(customer_email='jane-loc@example.com')
    assert order.delivery_location == location
    assert order.delivery_fee == Decimal('3.50')
    assert order.delivery_fee_pending is False
    assert order.total == order.subtotal + Decimal('3.50')


@pytest.mark.django_db
def test_checkout_without_delivery_location_flags_pending(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe', 'customer_email': 'jane-nolocation@example.com',
        'customer_phone': '+123456789', 'shipping_address': '123 Main St',
        'payment_method': 'cash_on_delivery',
    })
    order = Order.objects.get(customer_email='jane-nolocation@example.com')
    assert order.delivery_location is None
    assert order.delivery_fee == Decimal('0.00')
    assert order.delivery_fee_pending is True
    assert order.total == order.subtotal


@pytest.mark.django_db
def test_checkout_only_offers_active_delivery_locations(client, superuser_exists, product):
    DeliveryLocation.objects.create(name='Active Town', fee=Decimal('2.00'), is_active=True)
    DeliveryLocation.objects.create(name='Inactive Town', fee=Decimal('2.00'), is_active=False)
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.get(reverse('orders:checkout'))
    content = response.content.decode()
    assert 'Active Town' in content
    assert 'Inactive Town' not in content


@pytest.mark.django_db
def test_checkout_rejects_empty_cart(client, superuser_exists):
    response = client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe',
        'customer_email': 'jane@example.com',
        'customer_phone': '+123456789',
        'shipping_address': '123 Main St',
        'payment_method': 'cash_on_delivery',
    })
    assert response.status_code == 302
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_checkout_snapshots_price_survives_later_price_change(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe',
        'customer_email': 'jane@example.com',
        'customer_phone': '+123456789',
        'shipping_address': '123 Main St',
        'payment_method': 'cash_on_delivery',
    })
    order_item = OrderItem.objects.get(product=product)
    assert order_item.unit_price == Decimal('25.00')

    product.price = Decimal('999.00')
    product.save()

    order_item.refresh_from_db()
    assert order_item.unit_price == Decimal('25.00')


@pytest.mark.django_db
def test_order_confirmation_shows_receipt(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    client.post(reverse('orders:checkout'), {
        'customer_name': 'Jane Doe',
        'customer_email': 'jane@example.com',
        'customer_phone': '+123456789',
        'shipping_address': '123 Main St',
        'payment_method': 'cash_on_delivery',
    })
    order = Order.objects.get(customer_email='jane@example.com')
    response = client.get(reverse('orders:order_confirmation', args=[order.order_number]))
    assert response.status_code == 200
    assert order.order_number.encode() in response.content


@pytest.mark.django_db
def test_order_tracking_finds_order_by_number_and_email(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    response = client.post(reverse('orders:order_tracking'), {
        'order_number': order.order_number,
        'email': 'a@example.com',
    })
    assert response.status_code == 302
    assert response.url == reverse('orders:order_confirmation', args=[order.order_number])


@pytest.mark.django_db
def test_order_tracking_rejects_wrong_email(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    response = client.post(reverse('orders:order_tracking'), {
        'order_number': order.order_number,
        'email': 'wrong@example.com',
    })
    assert response.status_code == 200
    assert b'not find' in response.content.lower() or b'no order' in response.content.lower()


@pytest.mark.django_db
def test_cancel_order_computes_refund_with_fee(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('100.00'), delivery_fee=Decimal('0.00'),
        total=Decimal('100.00'), status='pending',
    )
    response = client.post(reverse('orders:order_cancel', args=[order.order_number]), {
        'email': 'a@example.com',
    })
    assert response.status_code == 302
    order.refresh_from_db()
    assert order.status == 'cancelled'
    assert order.transaction_fee == Decimal('5.00')
    assert order.refund_amount == Decimal('95.00')
    assert order.cancelled_at is not None


@pytest.mark.django_db
def test_cancel_order_rejects_shipped_order(client, superuser_exists):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('100.00'), delivery_fee=Decimal('0.00'),
        total=Decimal('100.00'), status='shipped',
    )
    client.post(reverse('orders:order_cancel', args=[order.order_number]), {
        'email': 'a@example.com',
    })
    order.refresh_from_db()
    assert order.status == 'shipped'
