from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APIClient

from apps.products.models import Category, Product


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def api_client(superuser_exists):
    return APIClient()


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test API Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Laptop', category=category, price=Decimal('999.00'), is_active=True,
    )


@pytest.mark.django_db
def test_category_list_endpoint_is_public(api_client):
    response = api_client.get(reverse('api:category-list'))
    assert response.status_code == 200


@pytest.mark.django_db
def test_product_list_endpoint_returns_seeded_data(api_client, product):
    response = api_client.get(reverse('api:product-list'))
    assert response.status_code == 200
    data = response.data['results'] if 'results' in response.data else response.data
    names = [item['name'] for item in data]
    assert 'Test Laptop' in names


@pytest.mark.django_db
def test_product_detail_endpoint_returns_uuid_id(api_client, product):
    response = api_client.get(reverse('api:product-detail', args=[product.pk]))
    assert response.status_code == 200
    assert response.data['id'] == str(product.pk)


@pytest.mark.django_db
def test_unauthenticated_write_is_rejected(api_client, category):
    response = api_client.post(reverse('api:product-list'), {
        'name': 'Should Fail',
        'category': category.pk,
        'price': '1.00',
    })
    assert response.status_code == 403


@pytest.mark.django_db
def test_authenticated_write_is_allowed(api_client, category):
    user = User.objects.create_user('shopadmin', password='password123')
    api_client.force_authenticate(user)
    response = api_client.post(reverse('api:product-list'), {
        'name': 'New Product',
        'category': category.pk,
        'price': '49.99',
    })
    assert response.status_code == 201
