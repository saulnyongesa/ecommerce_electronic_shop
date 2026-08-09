import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.core.models import Promotion


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


def test_promotion_list_requires_staff_login(client, db):
    response = client.get(reverse('dashboard:promotion_list'))
    assert response.status_code == 302


def test_promotion_list_shows_existing_promotions(staff_client):
    Promotion.objects.create(title='Existing Promo')
    response = staff_client.get(reverse('dashboard:promotion_list'))
    assert response.status_code == 200
    assert b'Existing Promo' in response.content


def test_promotion_create(staff_client):
    response = staff_client.post(reverse('dashboard:promotion_create'), {
        'title': 'New Promo', 'description': '', 'link_url': '', 'is_active': 'on',
        'start_at': '', 'end_at': '',
    })
    assert response.status_code == 302
    assert Promotion.objects.filter(title='New Promo').exists()


def test_promotion_edit(staff_client):
    promo = Promotion.objects.create(title='Old Title')
    response = staff_client.post(reverse('dashboard:promotion_edit', args=[promo.pk]), {
        'title': 'New Title', 'description': '', 'link_url': '', 'is_active': 'on',
        'start_at': '', 'end_at': '',
    })
    assert response.status_code == 302
    promo.refresh_from_db()
    assert promo.title == 'New Title'


def test_promotion_delete(staff_client):
    promo = Promotion.objects.create(title='Delete Me')
    response = staff_client.post(reverse('dashboard:promotion_delete', args=[promo.pk]))
    assert response.status_code == 302
    assert not Promotion.objects.filter(pk=promo.pk).exists()
