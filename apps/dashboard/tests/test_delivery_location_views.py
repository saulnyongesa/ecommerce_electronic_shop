from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.orders.models import DeliveryLocation, Order


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


def test_delivery_location_list_requires_staff(client, db):
    response = client.get(reverse('dashboard:delivery_location_list'))
    assert response.status_code == 302


def test_delivery_location_list_shows_existing(staff_client):
    DeliveryLocation.objects.create(name='Kisumu Town', fee=Decimal('2.50'))
    response = staff_client.get(reverse('dashboard:delivery_location_list'))
    assert response.status_code == 200
    assert b'Kisumu Town' in response.content


def test_delivery_location_create(staff_client):
    response = staff_client.post(reverse('dashboard:delivery_location_create'), {
        'name': 'Eldoret Town', 'fee': '3.00', 'is_active': 'on',
    })
    assert response.status_code == 302
    assert DeliveryLocation.objects.filter(name='Eldoret Town', fee=Decimal('3.00')).exists()


def test_delivery_location_edit(staff_client):
    location = DeliveryLocation.objects.create(name='Old Name', fee=Decimal('1.00'))
    response = staff_client.post(reverse('dashboard:delivery_location_edit', args=[location.pk]), {
        'name': 'New Name', 'fee': '5.00', 'is_active': 'on',
    })
    assert response.status_code == 302
    location.refresh_from_db()
    assert location.name == 'New Name'
    assert location.fee == Decimal('5.00')


def test_delivery_location_delete(staff_client):
    location = DeliveryLocation.objects.create(name='Delete Me', fee=Decimal('1.00'))
    response = staff_client.post(reverse('dashboard:delivery_location_delete', args=[location.pk]))
    assert response.status_code == 302
    assert not DeliveryLocation.objects.filter(pk=location.pk).exists()


def test_delivery_location_edit_modal_get_uses_minimal_template(staff_client):
    location = DeliveryLocation.objects.create(name='Modal Town', fee=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:delivery_location_edit', args=[location.pk]) + '?modal=1')
    assert response.status_code == 200
    assert b'dashboard-sidebar' not in response.content


def test_delivery_location_list_shows_quick_edit_and_delete_attributes(staff_client):
    location = DeliveryLocation.objects.create(name='Attr Town', fee=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:delivery_location_list'))
    content = response.content
    assert b'data-modal-url' in content
    assert b'data-confirm-delete-url' in content
    assert reverse('dashboard:delivery_location_delete', args=[location.pk]).encode() in content


@pytest.fixture
def pending_order(db):
    return Order.objects.create(
        customer_name='Jane', customer_email='pending@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('50.00'), delivery_fee=Decimal('0.00'),
        total=Decimal('50.00'), delivery_fee_pending=True,
    )


def test_order_set_delivery_fee_clears_pending_and_recomputes_total(staff_client, pending_order):
    response = staff_client.post(reverse('dashboard:order_set_delivery_fee', args=[pending_order.pk]), {
        'delivery_fee': '7.50',
    })
    assert response.status_code == 302
    pending_order.refresh_from_db()
    assert pending_order.delivery_fee_pending is False
    assert pending_order.delivery_fee == Decimal('7.50')
    assert pending_order.total == Decimal('57.50')


def test_order_set_delivery_fee_rejects_invalid_value(staff_client, pending_order):
    response = staff_client.post(reverse('dashboard:order_set_delivery_fee', args=[pending_order.pk]), {
        'delivery_fee': 'not-a-number',
    })
    assert response.status_code == 302
    pending_order.refresh_from_db()
    assert pending_order.delivery_fee_pending is True


def test_order_detail_shows_delivery_fee_form_when_pending(staff_client, pending_order):
    response = staff_client.get(reverse('dashboard:order_detail', args=[pending_order.pk]))
    assert response.status_code == 200
    assert b'Delivery fee needed' in response.content
