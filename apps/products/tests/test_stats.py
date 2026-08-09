from decimal import Decimal

import pytest

from apps.orders.models import Order, OrderItem
from apps.products.models import Category, Product, ProductView
from apps.products.stats import most_purchased_products, most_viewed_products


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Stats Category')


@pytest.fixture
def products(category):
    return [
        Product.objects.create(name=f'Stats Product {i}', category=category, price=Decimal('10.00'))
        for i in range(3)
    ]


@pytest.mark.django_db
def test_most_purchased_orders_by_total_quantity(products):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    OrderItem.objects.create(order=order, product=products[0], product_name=products[0].name, unit_price=Decimal('1'), quantity=5)
    OrderItem.objects.create(order=order, product=products[1], product_name=products[1].name, unit_price=Decimal('1'), quantity=2)
    OrderItem.objects.create(order=order, product=products[2], product_name=products[2].name, unit_price=Decimal('1'), quantity=8)

    result = most_purchased_products(limit=3)
    assert [p.pk for p in result] == [products[2].pk, products[0].pk, products[1].pk]


@pytest.mark.django_db
def test_most_purchased_respects_limit(products):
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    for product in products:
        OrderItem.objects.create(order=order, product=product, product_name=product.name, unit_price=Decimal('1'), quantity=1)

    result = most_purchased_products(limit=2)
    assert len(result) == 2


@pytest.mark.django_db
def test_most_purchased_empty_when_no_orders():
    assert most_purchased_products() == []


@pytest.mark.django_db
def test_most_viewed_orders_by_view_count(products):
    ProductView.objects.create(product=products[0], viewer_key='session:a')
    ProductView.objects.create(product=products[0], viewer_key='session:b')
    ProductView.objects.create(product=products[0], viewer_key='session:c')
    ProductView.objects.create(product=products[1], viewer_key='session:a')

    result = most_viewed_products(limit=3)
    assert result[0].pk == products[0].pk
    assert result[1].pk == products[1].pk
    assert products[2] not in result


@pytest.mark.django_db
def test_most_viewed_empty_when_no_views():
    assert most_viewed_products() == []
