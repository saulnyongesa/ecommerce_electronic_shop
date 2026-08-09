from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.core.models import Promotion
from apps.products.models import Category, Product


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


def test_dashboard_home_includes_shared_confirm_delete_modal(staff_client):
    response = staff_client.get(reverse('dashboard:home'))
    assert b'id="confirmDeleteModal"' in response.content
    assert b'id="confirmDeleteForm"' in response.content


def test_category_list_delete_button_uses_data_attributes_not_confirm(staff_client, db):
    category = Category.objects.create(name='Deletable Category')
    response = staff_client.get(reverse('dashboard:category_list'))
    content = response.content
    assert b'data-confirm-delete-url' in content
    assert b'onsubmit="return confirm(' not in content
    assert reverse('dashboard:category_delete', args=[category.pk]).encode() in content


def test_product_list_delete_button_uses_data_attributes_not_confirm(staff_client, db):
    category = Category.objects.create(name='Cat')
    product = Product.objects.create(name='Deletable Product', category=category, price=Decimal('1.00'))
    response = staff_client.get(reverse('dashboard:product_list'))
    content = response.content
    assert b'data-confirm-delete-url' in content
    assert b'onsubmit="return confirm(' not in content
    assert reverse('dashboard:product_delete', args=[product.pk]).encode() in content


def test_promotion_list_delete_button_uses_data_attributes_not_confirm(staff_client, db):
    promotion = Promotion.objects.create(title='Deletable Promo')
    response = staff_client.get(reverse('dashboard:promotion_list'))
    content = response.content
    assert b'data-confirm-delete-url' in content
    assert b'onsubmit="return confirm(' not in content
    assert reverse('dashboard:promotion_delete', args=[promotion.pk]).encode() in content


def test_category_delete_blocked_unpublish_uses_data_attributes(staff_client, db):
    category = Category.objects.create(name='Blocked Category')
    Product.objects.create(name='Blocking Product', category=category, price=Decimal('1.00'))
    response = staff_client.post(reverse('dashboard:category_delete', args=[category.pk]))
    assert response.status_code == 302
    response = staff_client.get(response.url)
    content = response.content
    assert b'data-confirm-delete-url' in content
    assert b'onsubmit="return confirm(' not in content
