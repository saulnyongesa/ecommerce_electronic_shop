from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.urls import reverse

from apps.products.models import Category, Product
from apps.products.views import PRODUCT_DETAIL_CACHE_KEY


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def superuser_exists(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Pagination Category')


@pytest.mark.django_db
def test_category_detail_paginates_products(client, superuser_exists, category):
    for i in range(30):
        Product.objects.create(name=f'Paginated Product {i}', category=category, price=Decimal('1.00'))

    response = client.get(reverse('products:category_detail', args=[category.slug]))
    assert response.status_code == 200
    assert len(response.context['products']) == 24

    response_page2 = client.get(reverse('products:category_detail', args=[category.slug]) + '?page=2')
    assert len(response_page2.context['products']) == 6


@pytest.mark.django_db
def test_dashboard_product_list_paginates(staff_client_25_products):
    client, category = staff_client_25_products
    response = client.get(reverse('dashboard:product_list'))
    assert response.status_code == 200
    assert len(response.context['products']) == 25

    response_page2 = client.get(reverse('dashboard:product_list') + '?page=2')
    assert len(response_page2.context['products']) == 5


@pytest.fixture
def staff_client_25_products(client, superuser_exists, category):
    client.force_login(superuser_exists)
    for i in range(30):
        Product.objects.create(name=f'Dashboard Product {i}', category=category, price=Decimal('1.00'))
    return client, category


@pytest.mark.django_db
def test_product_detail_caches_after_first_request(client, superuser_exists, category):
    product = Product.objects.create(name='Cached Product', category=category, price=Decimal('1.00'))
    assert cache.get(PRODUCT_DETAIL_CACHE_KEY.format(slug=product.slug)) is None

    client.get(reverse('products:product_detail', args=[product.slug]))

    assert cache.get(PRODUCT_DETAIL_CACHE_KEY.format(slug=product.slug)) is not None


@pytest.mark.django_db
def test_editing_product_in_dashboard_invalidates_cache(client, superuser_exists, category):
    product = Product.objects.create(name='Stale Product', category=category, price=Decimal('1.00'))
    client.get(reverse('products:product_detail', args=[product.slug]))
    assert cache.get(PRODUCT_DETAIL_CACHE_KEY.format(slug=product.slug)) is not None

    client.force_login(superuser_exists)
    client.post(reverse('dashboard:product_edit', args=[product.pk]), {
        'name': 'Updated Stale Product',
        'category': category.pk,
        'description': '',
        'price': '5.00',
        'stock_quantity': '1',
        'images-TOTAL_FORMS': '0', 'images-INITIAL_FORMS': '0',
        'images-MIN_NUM_FORMS': '0', 'images-MAX_NUM_FORMS': '5',
    })

    assert cache.get(PRODUCT_DETAIL_CACHE_KEY.format(slug=product.slug)) is None


@pytest.mark.django_db
def test_custom_404_page_shown_when_debug_false(client, superuser_exists, category, settings):
    settings.DEBUG = False
    settings.ALLOWED_HOSTS = ['testserver']
    response = client.get('/this-page-does-not-exist/')
    assert response.status_code == 404
    assert b"couldn't find that page" in response.content.lower()
    assert category.name.encode() in response.content
