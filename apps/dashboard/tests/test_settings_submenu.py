import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.core.models import SiteSettings


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


def test_settings_general_shows_submenu(staff_client):
    response = staff_client.get(reverse('dashboard:settings'))
    assert response.status_code == 200
    assert b'General' in response.content
    assert b'Payments' in response.content
    assert b'Appearance' in response.content


def test_settings_payments_get(staff_client):
    response = staff_client.get(reverse('dashboard:settings_payments'))
    assert response.status_code == 200
    assert b'mpesa_enabled' in response.content or b'M-Pesa' in response.content


def test_settings_payments_post_updates(staff_client):
    response = staff_client.post(reverse('dashboard:settings_payments'), {'mpesa_enabled': 'on'})
    assert response.status_code == 302
    assert response.url == reverse('dashboard:settings_payments')
    assert SiteSettings.load().mpesa_enabled is True


def test_settings_appearance_get(staff_client):
    response = staff_client.get(reverse('dashboard:settings_appearance'))
    assert response.status_code == 200
    assert b'#0BA84A' in response.content


def test_settings_appearance_post_updates_colors(staff_client):
    response = staff_client.post(reverse('dashboard:settings_appearance'), {
        'menu_color': '#123456', 'footer_color': '#654321', 'button_color': '#abcdef',
    })
    assert response.status_code == 302
    settings_obj = SiteSettings.load()
    assert settings_obj.menu_color == '#123456'
    assert settings_obj.footer_color == '#654321'
    assert settings_obj.button_color.lower() == '#abcdef'


def test_settings_appearance_requires_staff(client, db):
    response = client.get(reverse('dashboard:settings_appearance'))
    assert response.status_code == 302
