from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.orders.models import Order
from apps.products.models import Category, Product


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


@pytest.fixture
def phones(db):
    return Category.objects.create(name='Filter Test Phones')


@pytest.fixture
def laptops(db):
    return Category.objects.create(name='Filter Test Laptops')


def test_product_list_search_by_name(staff_client, phones):
    Product.objects.create(name='Samsung Galaxy S24', category=phones, price=Decimal('1.00'))
    Product.objects.create(name='iPhone 15', category=phones, price=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:product_list'), {'q': 'Galaxy'})
    content = response.content.decode()
    assert 'Samsung Galaxy S24' in content
    assert 'iPhone 15' not in content


def test_product_list_search_is_case_insensitive(staff_client, phones):
    Product.objects.create(name='Wireless Earbuds', category=phones, price=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:product_list'), {'q': 'wireless'})
    assert b'Wireless Earbuds' in response.content


def test_product_list_search_combines_with_category_filter(staff_client, phones, laptops):
    Product.objects.create(name='Gaming Laptop', category=laptops, price=Decimal('1.00'))
    Product.objects.create(name='Gaming Phone', category=phones, price=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:product_list'), {'q': 'Gaming', 'category': laptops.slug})
    content = response.content.decode()
    assert 'Gaming Laptop' in content
    assert 'Gaming Phone' not in content


def test_product_list_filters_by_category(staff_client, phones, laptops):
    Product.objects.create(name='Phone One', category=phones, price=Decimal('1.00'))
    Product.objects.create(name='Laptop One', category=laptops, price=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:product_list'), {'category': phones.slug})
    content = response.content.decode()
    assert 'Phone One' in content
    assert 'Laptop One' not in content


def test_product_list_filters_by_status(staff_client, phones):
    Product.objects.create(name='Active Phone', category=phones, price=Decimal('1.00'), is_active=True)
    Product.objects.create(name='Retired Phone', category=phones, price=Decimal('1.00'), is_active=False)
    response = staff_client.get(reverse('dashboard:product_list'), {'status': 'inactive'})
    content = response.content.decode()
    assert 'Retired Phone' in content
    assert 'Active Phone' not in content


def test_product_list_combines_category_and_status_filters(staff_client, phones, laptops):
    Product.objects.create(name='Match Product', category=phones, price=Decimal('1.00'), is_active=True)
    Product.objects.create(name='Wrong Category', category=laptops, price=Decimal('1.00'), is_active=True)
    Product.objects.create(name='Wrong Status', category=phones, price=Decimal('1.00'), is_active=False)
    response = staff_client.get(reverse('dashboard:product_list'), {'category': phones.slug, 'status': 'active'})
    content = response.content.decode()
    assert 'Match Product' in content
    assert 'Wrong Category' not in content
    assert 'Wrong Status' not in content


@pytest.fixture
def order_factory(db):
    def make(status):
        return Order.objects.create(
            customer_name='Jane', customer_email=f'{status}@example.com', customer_phone='1',
            shipping_address='addr', subtotal=Decimal('10.00'), delivery_fee=Decimal('5.00'),
            total=Decimal('15.00'), status=status,
        )
    return make


def test_order_list_filters_by_status(staff_client, order_factory):
    pending = order_factory('pending')
    delivered = order_factory('delivered')
    response = staff_client.get(reverse('dashboard:order_list'), {'status': 'delivered'})
    content = response.content.decode()
    assert delivered.order_number in content
    assert pending.order_number not in content


def test_order_list_no_filter_shows_all(staff_client, order_factory):
    pending = order_factory('pending')
    delivered = order_factory('delivered')
    response = staff_client.get(reverse('dashboard:order_list'))
    content = response.content.decode()
    assert pending.order_number in content
    assert delivered.order_number in content


def test_product_list_pagination_preserves_filter_querystring(staff_client, phones):
    for i in range(30):
        Product.objects.create(name=f'Phone {i}', category=phones, price=Decimal('1.00'), is_active=True)
    response = staff_client.get(reverse('dashboard:product_list'), {'status': 'active'})
    content = response.content.decode()
    assert 'status=active' in content
    assert 'page=2' in content
