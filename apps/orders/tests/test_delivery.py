from decimal import Decimal

import pytest

from apps.orders.delivery import MockDeliveryProvider, get_delivery_provider
from apps.orders.models import Order


@pytest.fixture
def order(db):
    return Order.objects.create(
        customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )


def test_mock_provider_creates_shipment_with_tracking_number(order):
    provider = MockDeliveryProvider()
    tracking_number = provider.create_shipment(order)
    assert tracking_number
    assert isinstance(tracking_number, str)


def test_mock_provider_tracking_numbers_are_unique(order):
    provider = MockDeliveryProvider()
    first = provider.create_shipment(order)
    second = provider.create_shipment(order)
    assert first != second


def test_mock_provider_get_status_returns_known_value(order):
    provider = MockDeliveryProvider()
    tracking_number = provider.create_shipment(order)
    status = provider.get_status(tracking_number)
    assert status in {'pending', 'processing', 'shipped', 'delivered'}


def test_get_delivery_provider_returns_mock_by_default():
    provider = get_delivery_provider()
    assert isinstance(provider, MockDeliveryProvider)
    assert provider.name == 'mock'
