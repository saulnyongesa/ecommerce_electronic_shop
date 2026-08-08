from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.urls import reverse

from apps.dashboard.live_stats import CACHE_KEY, compute_stats, get_cached_stats, refresh_cached_stats
from apps.orders.models import Order
from apps.products.models import Category, Product


@pytest.fixture(autouse=True)
def clear_cache():
    cache.delete(CACHE_KEY)
    yield
    cache.delete(CACHE_KEY)


@pytest.mark.django_db
def test_compute_stats_counts_products_categories_orders():
    categories_before = Category.objects.count()  # data migration seeds 4 defaults
    category = Category.objects.create(name='Test Live Stats Category')
    Product.objects.create(name='P1', category=category, price=Decimal('1.00'))
    Product.objects.create(name='P2', category=category, price=Decimal('1.00'))
    Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'),
        total=Decimal('2'), status='pending',
    )

    stats = compute_stats()

    assert stats['product_count'] == 2
    assert stats['category_count'] == categories_before + 1
    assert stats['order_count'] == 1
    assert stats['pending_order_count'] == 1
    assert 'updated_at' in stats


@pytest.mark.django_db
def test_compute_stats_pending_count_excludes_shipped_orders():
    Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'),
        total=Decimal('2'), status='shipped',
    )
    stats = compute_stats()
    assert stats['order_count'] == 1
    assert stats['pending_order_count'] == 0


@pytest.mark.django_db
def test_refresh_cached_stats_populates_cache():
    assert get_cached_stats() is None
    stats = refresh_cached_stats()
    assert get_cached_stats() == stats


@pytest.mark.django_db
def test_live_stats_endpoint_requires_staff(client):
    response = client.get(reverse('dashboard:live_stats'))
    assert response.status_code == 302


@pytest.mark.django_db
def test_live_stats_endpoint_returns_cached_data(client):
    admin = User.objects.create_superuser('admin', 'admin@example.com', 'password123')
    client.force_login(admin)
    refresh_cached_stats()

    response = client.get(reverse('dashboard:live_stats'))
    assert response.status_code == 200
    data = response.json()
    assert 'product_count' in data
    assert 'updated_at' in data


@pytest.mark.django_db
def test_live_stats_endpoint_falls_back_when_cache_empty(client):
    admin = User.objects.create_superuser('admin', 'admin@example.com', 'password123')
    client.force_login(admin)
    assert get_cached_stats() is None

    response = client.get(reverse('dashboard:live_stats'))
    assert response.status_code == 200
    assert 'product_count' in response.json()
