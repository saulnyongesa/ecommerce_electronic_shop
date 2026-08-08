import random
import string
from abc import ABC, abstractmethod

from django.conf import settings


class DeliveryProvider(ABC):
    name = 'base'

    @abstractmethod
    def create_shipment(self, order):
        """Register a shipment with the provider and return a tracking number."""

    @abstractmethod
    def get_status(self, tracking_number):
        """Return the provider's current status for a tracking number."""


class MockDeliveryProvider(DeliveryProvider):
    """Local stand-in for a real courier integration (e.g. G4S).

    Simulates the same interface a real provider adapter would implement,
    so swapping in a real one later is a drop-in change behind
    get_delivery_provider() -- no caller code needs to change.
    """

    name = 'mock'

    def create_shipment(self, order):
        suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
        return f'MOCK-{suffix}'

    def get_status(self, tracking_number):
        return random.choice(['pending', 'processing', 'shipped', 'delivered'])


PROVIDERS = {
    'mock': MockDeliveryProvider,
}


def get_delivery_provider():
    provider_name = getattr(settings, 'DELIVERY_PROVIDER', 'mock')
    provider_class = PROVIDERS.get(provider_name, MockDeliveryProvider)
    return provider_class()
