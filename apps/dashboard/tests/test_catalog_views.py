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
    return Category.objects.create(name='Test Dashboard Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Dashboard Product', category=category, price=Decimal('10.00'),
    )


def _empty_gallery_management_form():
    return {
        'images-TOTAL_FORMS': '0', 'images-INITIAL_FORMS': '0',
        'images-MIN_NUM_FORMS': '0', 'images-MAX_NUM_FORMS': '5',
    }


# --- Category CRUD ---

def test_category_list_requires_staff(client, category):
    response = client.get(reverse('dashboard:category_list'))
    assert response.status_code == 302


def test_category_list_shows_categories(staff_client, category):
    response = staff_client.get(reverse('dashboard:category_list'))
    assert response.status_code == 200
    assert category.name.encode() in response.content


def test_category_create(staff_client):
    response = staff_client.post(reverse('dashboard:category_create'), {
        'name': 'New Category', 'icon': 'bi-box',
    })
    assert response.status_code == 302
    assert Category.objects.filter(name='New Category').exists()


def test_category_edit(staff_client, category):
    response = staff_client.post(reverse('dashboard:category_edit', args=[category.pk]), {
        'name': 'Renamed Category', 'icon': 'bi-box',
    })
    assert response.status_code == 302
    category.refresh_from_db()
    assert category.name == 'Renamed Category'


def test_category_delete(staff_client, category):
    response = staff_client.post(reverse('dashboard:category_delete', args=[category.pk]))
    assert response.status_code == 302
    assert not Category.objects.filter(pk=category.pk).exists()


# --- Product CRUD ---

def test_product_list_requires_staff(client, product):
    response = client.get(reverse('dashboard:product_list'))
    assert response.status_code == 302


def test_product_list_shows_products(staff_client, product):
    response = staff_client.get(reverse('dashboard:product_list'))
    assert response.status_code == 200
    assert product.name.encode() in response.content


def test_product_create(staff_client, category):
    response = staff_client.post(reverse('dashboard:product_create'), {
        'name': 'New Product',
        'category': category.pk,
        'description': '<p>Great product</p>',
        'price': '19.99',
        'stock_quantity': '5',
        'is_active': 'on',
        **_empty_gallery_management_form(),
    })
    assert response.status_code == 302
    created = Product.objects.get(name='New Product')
    assert created.slug
    assert created.description == '<p>Great product</p>'


def test_product_edit_page_renders(staff_client, product):
    # Regression test: the CKEditor 5 widget's template references the
    # {% url 'ck_editor_5_upload_file' %} URL name unconditionally, even
    # with no upload button configured -- if that URL isn't wired in
    # config/urls.py, rendering the form 500s. Every other test in this
    # file only POSTs (which redirects on success without ever rendering
    # the widget), so this GET is the one that actually exercises it.
    response = staff_client.get(reverse('dashboard:product_edit', args=[product.pk]))
    assert response.status_code == 200


def test_product_create_page_renders(staff_client):
    response = staff_client.get(reverse('dashboard:product_create'))
    assert response.status_code == 200


def test_product_edit(staff_client, product, category):
    response = staff_client.post(reverse('dashboard:product_edit', args=[product.pk]), {
        'name': 'Updated Name',
        'category': category.pk,
        'description': '',
        'price': '15.00',
        'stock_quantity': '3',
        **_empty_gallery_management_form(),
    })
    assert response.status_code == 302
    product.refresh_from_db()
    assert product.name == 'Updated Name'
    assert product.price == Decimal('15.00')


def test_product_edit_preserves_original_slug(staff_client, product, category):
    original_slug = product.slug
    staff_client.post(reverse('dashboard:product_edit', args=[product.pk]), {
        'name': 'Completely Different Name',
        'category': category.pk,
        'description': '',
        'price': '15.00',
        'stock_quantity': '3',
        **_empty_gallery_management_form(),
    })
    product.refresh_from_db()
    assert product.slug == original_slug


def test_product_delete(staff_client, product):
    response = staff_client.post(reverse('dashboard:product_delete', args=[product.pk]))
    assert response.status_code == 302
    assert not Product.objects.filter(pk=product.pk).exists()
