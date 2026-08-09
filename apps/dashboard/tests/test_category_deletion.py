from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.products.models import Category, Product


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Deletable Category')


@pytest.fixture
def other_category(db):
    return Category.objects.create(name='Test Other Category')


def test_delete_empty_category_succeeds(staff_client, category):
    response = staff_client.post(reverse('dashboard:category_delete', args=[category.pk]))
    assert response.status_code == 302
    assert response.url == reverse('dashboard:category_list')
    assert not Category.objects.filter(pk=category.pk).exists()


def test_delete_category_with_products_is_blocked(staff_client, category):
    Product.objects.create(name='P1', category=category, price=Decimal('1.00'))
    response = staff_client.post(reverse('dashboard:category_delete', args=[category.pk]))
    assert response.status_code == 302
    assert response.url == reverse('dashboard:category_delete_blocked', args=[category.pk])
    assert Category.objects.filter(pk=category.pk).exists()


def test_delete_blocked_page_lists_products(staff_client, category):
    product = Product.objects.create(name='Blocking Product', category=category, price=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:category_delete_blocked', args=[category.pk]))
    assert response.status_code == 200
    assert product.name.encode() in response.content


def test_reassign_product_moves_it_to_new_category(staff_client, category, other_category):
    product = Product.objects.create(name='P1', category=category, price=Decimal('1.00'))
    response = staff_client.post(
        reverse('dashboard:category_reassign_product', args=[category.pk, product.pk]),
        {'new_category': other_category.pk},
    )
    assert response.status_code == 302
    product.refresh_from_db()
    assert product.category == other_category


def test_reassign_then_delete_succeeds(staff_client, category, other_category):
    product = Product.objects.create(name='P1', category=category, price=Decimal('1.00'))
    staff_client.post(
        reverse('dashboard:category_reassign_product', args=[category.pk, product.pk]),
        {'new_category': other_category.pk},
    )
    response = staff_client.post(reverse('dashboard:category_delete', args=[category.pk]))
    assert response.status_code == 302
    assert response.url == reverse('dashboard:category_list')
    assert not Category.objects.filter(pk=category.pk).exists()


def test_unpublish_product_deactivates_without_deleting(staff_client, category):
    product = Product.objects.create(name='P1', category=category, price=Decimal('1.00'), is_active=True)
    response = staff_client.post(
        reverse('dashboard:category_unpublish_product', args=[category.pk, product.pk]),
    )
    assert response.status_code == 302
    product.refresh_from_db()
    assert product.is_active is False
    assert Product.objects.filter(pk=product.pk).exists()
    assert product.category == category


def test_unpublish_all_then_delete_category_still_blocked_until_removed(staff_client, category):
    # Unpublishing (is_active=False) does not remove the product from the
    # category -- deletion must still be blocked, since the category still
    # has products (just inactive ones). Only reassignment or product
    # deletion actually empties the category.
    product = Product.objects.create(name='P1', category=category, price=Decimal('1.00'), is_active=True)
    staff_client.post(reverse('dashboard:category_unpublish_product', args=[category.pk, product.pk]))
    response = staff_client.post(reverse('dashboard:category_delete', args=[category.pk]))
    assert response.status_code == 302
    assert response.url == reverse('dashboard:category_delete_blocked', args=[category.pk])
    assert Category.objects.filter(pk=category.pk).exists()


def test_category_delete_blocked_page_requires_staff(client, category):
    Product.objects.create(name='P1', category=category, price=Decimal('1.00'))
    response = client.get(reverse('dashboard:category_delete_blocked', args=[category.pk]))
    assert response.status_code == 302
