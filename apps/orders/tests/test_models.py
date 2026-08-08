import uuid
from decimal import Decimal

import pytest
from django.contrib.auth.models import User

from apps.orders.models import Cart, CartItem, Order, OrderItem
from apps.products.models import Category, Product


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Orders Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Product', category=category, price=Decimal('49.99'), stock_quantity=10,
    )


@pytest.mark.django_db
def test_cart_item_unique_per_product(product):
    cart = Cart.objects.create(session_key='abc123')
    CartItem.objects.create(cart=cart, product=product, quantity=1)
    with pytest.raises(Exception):
        CartItem.objects.create(cart=cart, product=product, quantity=2)


@pytest.mark.django_db
def test_cart_total_sums_line_items(product):
    cart = Cart.objects.create(session_key='abc123')
    CartItem.objects.create(cart=cart, product=product, quantity=3)
    assert cart.total() == Decimal('149.97')


@pytest.mark.django_db
def test_cart_item_line_total(product):
    cart = Cart.objects.create(session_key='abc123')
    item = CartItem.objects.create(cart=cart, product=product, quantity=2)
    assert item.line_total() == Decimal('99.98')


@pytest.mark.django_db
def test_order_has_uuid_primary_key():
    order = Order.objects.create(
        customer_name='Jane Doe', customer_email='jane@example.com',
        customer_phone='+100', shipping_address='123 Main St',
        subtotal=Decimal('10.00'), delivery_fee=Decimal('5.00'), total=Decimal('15.00'),
    )
    assert isinstance(order.pk, uuid.UUID)


@pytest.mark.django_db
def test_order_number_auto_generated_and_unique():
    first = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    second = Order.objects.create(
        customer_name='B', customer_email='b@example.com', customer_phone='2',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    assert first.order_number
    assert first.order_number != second.order_number
    assert first.order_number.startswith('ORD-')


@pytest.mark.django_db
def test_order_default_status_is_pending():
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    assert order.status == 'pending'


@pytest.mark.django_db
def test_order_is_cancellable_only_when_pending_or_processing():
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
        status='pending',
    )
    assert order.is_cancellable() is True

    order.status = 'shipped'
    assert order.is_cancellable() is False

    order.status = 'cancelled'
    assert order.is_cancellable() is False


@pytest.mark.django_db
def test_order_item_line_total_computed_on_save(product):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    item = OrderItem.objects.create(
        order=order, product=product, product_name=product.name,
        unit_price=product.price, quantity=2,
    )
    assert item.line_total == Decimal('99.98')


@pytest.mark.django_db
def test_order_item_survives_product_deletion(product):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    item = OrderItem.objects.create(
        order=order, product=product, product_name=product.name,
        unit_price=product.price, quantity=1,
    )
    product.delete()
    item.refresh_from_db()
    assert item.product is None
    assert item.product_name == 'Test Product'


@pytest.mark.django_db
def test_order_can_be_linked_to_authenticated_user(product):
    user = User.objects.create_user('customer1', password='password123')
    order = Order.objects.create(
        user=user, customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    assert order.user == user
