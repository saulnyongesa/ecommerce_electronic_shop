import uuid
from decimal import Decimal

import pytest

from apps.products.models import Category, Product


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Category')


@pytest.mark.django_db
def test_category_slug_auto_generated():
    category = Category.objects.create(name='Wearables')
    assert category.slug == 'wearables'


@pytest.mark.django_db
def test_product_has_uuid_primary_key(category):
    product = Product.objects.create(
        name='Test Phone', category=category, price=Decimal('199.99'),
    )
    assert isinstance(product.pk, uuid.UUID)


@pytest.mark.django_db
def test_product_slug_auto_generated(category):
    product = Product.objects.create(
        name='Galaxy S24', category=category, price=Decimal('899.00'),
    )
    assert product.slug == 'galaxy-s24'


@pytest.mark.django_db
def test_duplicate_name_gets_unique_slug(category):
    first = Product.objects.create(name='Charger', category=category, price=Decimal('9.99'))
    second = Product.objects.create(name='Charger', category=category, price=Decimal('9.99'))
    assert first.slug != second.slug
    assert second.slug.startswith('charger-')


@pytest.mark.django_db
def test_product_ids_never_collide(category):
    products = [
        Product.objects.create(name=f'Item {i}', category=category, price=Decimal('1.00'))
        for i in range(5)
    ]
    ids = {p.pk for p in products}
    assert len(ids) == 5


@pytest.mark.django_db
def test_category_str_and_product_str(category):
    assert str(category) == 'Test Category'
    product = Product.objects.create(name='Test Phone', category=category, price=Decimal('1.00'))
    assert str(product) == 'Test Phone'
