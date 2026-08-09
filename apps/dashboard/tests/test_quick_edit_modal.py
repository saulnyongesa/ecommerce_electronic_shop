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


@pytest.fixture
def category(db):
    return Category.objects.create(name='Quick Edit Category')


@pytest.fixture
def product(category):
    return Product.objects.create(name='Quick Edit Product', category=category, price=Decimal('9.99'))


@pytest.fixture
def promotion(db):
    return Promotion.objects.create(title='Quick Edit Promo')


def test_category_list_shows_quick_edit_trigger(staff_client, category):
    response = staff_client.get(reverse('dashboard:category_list'))
    assert b'data-modal-url' in response.content
    assert reverse('dashboard:category_edit', args=[category.pk]).encode() in response.content


def test_category_edit_modal_get_uses_minimal_template(staff_client, category):
    response = staff_client.get(reverse('dashboard:category_edit', args=[category.pk]) + '?modal=1')
    assert response.status_code == 200
    assert b'dashboard-sidebar' not in response.content


def test_category_edit_modal_post_returns_postmessage_success(staff_client, category):
    response = staff_client.post(reverse('dashboard:category_edit', args=[category.pk]), {
        'name': 'Renamed via modal', 'icon': 'bi-box', 'modal': '1',
    })
    assert response.status_code == 200
    assert b'dashboard:formSuccess' in response.content
    category.refresh_from_db()
    assert category.name == 'Renamed via modal'


def test_product_list_shows_quick_edit_trigger(staff_client, product):
    response = staff_client.get(reverse('dashboard:product_list'))
    assert b'data-modal-url' in response.content


def test_product_edit_modal_get_uses_minimal_template(staff_client, product):
    response = staff_client.get(reverse('dashboard:product_edit', args=[product.pk]) + '?modal=1')
    assert response.status_code == 200
    assert b'dashboard-sidebar' not in response.content


def test_product_edit_modal_post_returns_postmessage_success(staff_client, product):
    response = staff_client.post(reverse('dashboard:product_edit', args=[product.pk]), {
        'name': 'Renamed Product', 'category': product.category_id, 'description': '',
        'price': '9.99', 'stock_quantity': '1', 'is_active': 'on', 'modal': '1',
    })
    assert response.status_code == 200
    assert b'dashboard:formSuccess' in response.content
    product.refresh_from_db()
    assert product.name == 'Renamed Product'


def test_promotion_list_shows_quick_edit_trigger(staff_client, promotion):
    response = staff_client.get(reverse('dashboard:promotion_list'))
    assert b'data-modal-url' in response.content


def test_promotion_edit_modal_post_returns_postmessage_success(staff_client, promotion):
    response = staff_client.post(reverse('dashboard:promotion_edit', args=[promotion.pk]), {
        'title': 'Renamed Promo', 'description': '', 'link_url': '', 'is_active': 'on',
        'start_at': '', 'end_at': '', 'modal': '1',
    })
    assert response.status_code == 200
    assert b'dashboard:formSuccess' in response.content
    promotion.refresh_from_db()
    assert promotion.title == 'Renamed Promo'
