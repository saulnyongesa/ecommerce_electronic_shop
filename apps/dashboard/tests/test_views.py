from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.core.models import SiteSettings
from apps.orders.models import Order


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


@pytest.mark.django_db
def test_setup_view_shows_form_when_no_superuser(client):
    response = client.get(reverse('dashboard:setup'))
    assert response.status_code == 200
    assert b'password' in response.content.lower()


@pytest.mark.django_db
def test_setup_view_creates_superuser_and_logs_in(client):
    response = client.post(reverse('dashboard:setup'), {
        'username': 'firstadmin',
        'email': 'firstadmin@example.com',
        'password1': 'a-strong-password-1',
        'password2': 'a-strong-password-1',
    })
    assert response.status_code == 302
    assert response.url == reverse('dashboard:home')
    user = User.objects.get(username='firstadmin')
    assert user.is_superuser
    assert user.is_staff


@pytest.mark.django_db
def test_setup_view_redirects_away_once_superuser_exists(client, superuser):
    response = client.get(reverse('dashboard:setup'))
    assert response.status_code == 302
    assert response.url == reverse('dashboard:login')


@pytest.mark.django_db
def test_dashboard_home_requires_login(client, superuser):
    response = client.get(reverse('dashboard:home'))
    assert response.status_code == 302
    assert reverse('dashboard:login') in response.url


def test_dashboard_home_loads_for_staff(staff_client):
    response = staff_client.get(reverse('dashboard:home'))
    assert response.status_code == 200


def test_branding_form_get_shows_current_values(staff_client):
    SiteSettings.load()
    response = staff_client.get(reverse('dashboard:branding'))
    assert response.status_code == 200
    assert b'Electronic Shop' in response.content


def test_branding_form_post_updates_settings(staff_client):
    response = staff_client.post(reverse('dashboard:branding'), {
        'company_name': 'Updated Shop Name',
        'bio': 'New bio',
        'tel': '+123456789',
        'whatsapp': '+123456789',
        'email': 'shop@example.com',
        'address': '123 Main St',
        'theme': 'dark',
    })
    assert response.status_code == 200
    settings_obj = SiteSettings.load()
    assert settings_obj.company_name == 'Updated Shop Name'
    assert settings_obj.theme == 'dark'
    assert b'postMessage' in response.content


@pytest.mark.django_db
def test_settings_page_requires_staff(client):
    response = client.get(reverse('dashboard:settings'))
    assert response.status_code == 302


def test_settings_page_get_shows_current_values(staff_client):
    SiteSettings.load()
    response = staff_client.get(reverse('dashboard:settings'))
    assert response.status_code == 200
    assert b'Electronic Shop' in response.content


def test_settings_page_post_updates_and_redirects(staff_client):
    response = staff_client.post(reverse('dashboard:settings'), {
        'company_name': 'Settings Page Shop',
        'bio': 'New bio',
        'tel': '+123456789',
        'whatsapp': '+123456789',
        'email': 'shop@example.com',
        'address': '123 Main St',
        'theme': 'blue',
    })
    assert response.status_code == 302
    assert response.url == reverse('dashboard:settings')
    settings_obj = SiteSettings.load()
    assert settings_obj.company_name == 'Settings Page Shop'
    assert settings_obj.theme == 'blue'


@pytest.fixture
def order(db):
    return Order.objects.create(
        customer_name='Jane Doe', customer_email='jane@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('10.00'), delivery_fee=Decimal('5.00'),
        total=Decimal('15.00'),
    )


def test_order_list_requires_staff(client, order):
    response = client.get(reverse('dashboard:order_list'))
    assert response.status_code == 302


def test_order_list_shows_orders(staff_client, order):
    response = staff_client.get(reverse('dashboard:order_list'))
    assert response.status_code == 200
    assert order.order_number.encode() in response.content


def test_order_detail_shows_order(staff_client, order):
    response = staff_client.get(reverse('dashboard:order_detail', args=[order.pk]))
    assert response.status_code == 200
    assert order.customer_name.encode() in response.content


def test_order_detail_updates_status(staff_client, order):
    response = staff_client.post(reverse('dashboard:order_detail', args=[order.pk]), {
        'status': 'processing',
    })
    assert response.status_code == 302
    order.refresh_from_db()
    assert order.status == 'processing'
