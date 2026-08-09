from decimal import Decimal

import pytest

from apps.orders.models import DeliveryLocation


@pytest.mark.django_db
def test_delivery_location_str_includes_fee():
    location = DeliveryLocation.objects.create(name='Mombasa Town', fee=Decimal('4.00'))
    assert 'Mombasa Town' in str(location)
    assert '4.00' in str(location)


@pytest.mark.django_db
def test_delivery_locations_ordered_by_name():
    DeliveryLocation.objects.create(name='Zanzibar Road', fee=Decimal('1.00'))
    DeliveryLocation.objects.create(name='Airport Road', fee=Decimal('1.00'))
    names = list(DeliveryLocation.objects.values_list('name', flat=True))
    assert names == sorted(names)
