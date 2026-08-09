from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.orders.models import Order, OrderItem
from apps.products.models import Category, Product, ProductView


@pytest.fixture
def superuser_exists(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Discovery Category')


@pytest.mark.django_db
def test_most_viewed_page_loads_and_orders_by_views(client, superuser_exists, category):
    popular = Product.objects.create(name='Popular Product', category=category, price=Decimal('1.00'))
    quiet = Product.objects.create(name='Quiet Product', category=category, price=Decimal('1.00'))
    ProductView.objects.create(product=popular, viewer_key='session:a')
    ProductView.objects.create(product=popular, viewer_key='session:b')
    ProductView.objects.create(product=quiet, viewer_key='session:a')

    response = client.get(reverse('products:most_viewed'))
    assert response.status_code == 200
    content = response.content.decode()
    assert content.index('Popular Product') < content.index('Quiet Product')


@pytest.mark.django_db
def test_best_sellers_page_loads_and_orders_by_quantity(client, superuser_exists, category):
    bestseller = Product.objects.create(name='Bestseller Product', category=category, price=Decimal('1.00'))
    laggard = Product.objects.create(name='Laggard Product', category=category, price=Decimal('1.00'))
    order = Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    OrderItem.objects.create(order=order, product=bestseller, product_name=bestseller.name, unit_price=Decimal('1'), quantity=10)
    OrderItem.objects.create(order=order, product=laggard, product_name=laggard.name, unit_price=Decimal('1'), quantity=1)

    response = client.get(reverse('products:best_sellers'))
    assert response.status_code == 200
    content = response.content.decode()
    assert content.index('Bestseller Product') < content.index('Laggard Product')
