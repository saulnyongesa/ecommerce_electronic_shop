from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from apps.dashboard.analytics import activity_over_time, orders_by_status, sales_over_time
from apps.orders.models import Order
from apps.products.models import Category, Product, ProductView


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


def _make_order(status='pending', total=Decimal('10.00')):
    return Order.objects.create(
        customer_name='Jane', customer_email='jane-analytics@example.com', customer_phone='1',
        shipping_address='addr', subtotal=total, delivery_fee=Decimal('0'), total=total, status=status,
    )


@pytest.mark.django_db
def test_sales_over_time_sums_totals_for_today():
    _make_order(total=Decimal('10.00'))
    _make_order(total=Decimal('15.00'))
    result = sales_over_time('daily')
    assert sum(result['values']) == 25.0
    assert len(result['labels']) == len(result['values'])


@pytest.mark.django_db
def test_sales_over_time_excludes_orders_outside_window():
    old_order = _make_order(total=Decimal('99.00'))
    Order.objects.filter(pk=old_order.pk).update(created_at=timezone.now() - timezone.timedelta(days=30))
    result = sales_over_time('daily')
    assert sum(result['values']) == 0.0


@pytest.mark.django_db
def test_orders_by_status_counts_each_status():
    _make_order(status='pending')
    _make_order(status='pending')
    _make_order(status='delivered')
    result = orders_by_status('daily')
    counts = dict(zip(result['labels'], result['values'], strict=True))
    assert counts['Pending'] == 2
    assert counts['Delivered'] == 1


@pytest.mark.django_db
def test_activity_over_time_counts_product_views():
    category = Category.objects.create(name='Analytics Category')
    product = Product.objects.create(name='Analytics Product', category=category, price=Decimal('1.00'))
    ProductView.objects.create(product=product, viewer_key='session:a')
    ProductView.objects.create(product=product, viewer_key='session:b')
    result = activity_over_time('daily')
    assert sum(result['values']) == 2


@pytest.mark.django_db
def test_analytics_data_endpoint_requires_staff(client):
    response = client.get(reverse('dashboard:analytics_data'))
    assert response.status_code == 302


def test_analytics_data_endpoint_returns_expected_shape(staff_client):
    response = staff_client.get(reverse('dashboard:analytics_data'), {'period': 'weekly'})
    assert response.status_code == 200
    data = response.json()
    assert data['period'] == 'weekly'
    assert 'sales_over_time' in data
    assert 'orders_by_status' in data
    assert 'activity_over_time' in data


def test_analytics_data_endpoint_defaults_to_daily_for_unknown_period(staff_client):
    response = staff_client.get(reverse('dashboard:analytics_data'), {'period': 'yearly'})
    assert response.status_code == 200
    assert response.json()['period'] == 'daily'


def test_dashboard_home_renders_chart_canvases(staff_client):
    response = staff_client.get(reverse('dashboard:home'))
    assert response.status_code == 200
    assert b'id="salesChart"' in response.content
    assert b'id="statusChart"' in response.content
    assert b'id="activityChart"' in response.content
    assert b'id="analyticsPeriod"' in response.content
