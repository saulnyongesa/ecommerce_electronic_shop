from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.products.models import Category, Product


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Widgets')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Laptop', category=category, price=Decimal('999.00'), is_active=True,
    )


@pytest.mark.django_db
def test_category_list_shows_seeded_categories(client, superuser_exists):
    response = client.get(reverse('products:category_list'))
    assert response.status_code == 200
    assert b'Phones' in response.content


@pytest.mark.django_db
def test_category_detail_shows_active_products(client, superuser_exists, category, product):
    response = client.get(reverse('products:category_detail', args=[category.slug]))
    assert response.status_code == 200
    assert b'Test Laptop' in response.content


@pytest.mark.django_db
def test_category_detail_hides_inactive_products(client, superuser_exists, category):
    Product.objects.create(
        name='Hidden Product', category=category, price=Decimal('1.00'), is_active=False,
    )
    response = client.get(reverse('products:category_detail', args=[category.slug]))
    assert b'Hidden Product' not in response.content


@pytest.mark.django_db
def test_product_detail_loads(client, superuser_exists, product):
    response = client.get(reverse('products:product_detail', args=[product.slug]))
    assert response.status_code == 200
    assert b'Test Laptop' in response.content


@pytest.mark.django_db
def test_product_detail_404_for_unknown_slug(client, superuser_exists):
    response = client.get(reverse('products:product_detail', args=['does-not-exist']))
    assert response.status_code == 404
