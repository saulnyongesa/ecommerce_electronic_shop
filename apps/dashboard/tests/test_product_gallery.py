import io
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.products.models import Category, Product, ProductImage


def _make_uploaded_image(name='gallery.png', color='green'):
    buffer = io.BytesIO()
    Image.new('RGB', (50, 50), color).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


@pytest.fixture
def category(db):
    return Category.objects.create(name='Gallery Dashboard Category')


@pytest.fixture
def product(category):
    return Product.objects.create(name='Gallery Dashboard Product', category=category, price=Decimal('9.99'))


def _management_form_data(total=5, initial=0):
    return {
        'images-TOTAL_FORMS': str(total),
        'images-INITIAL_FORMS': str(initial),
        'images-MIN_NUM_FORMS': '0',
        'images-MAX_NUM_FORMS': '5',
    }


def test_product_create_page_renders_five_gallery_slots(staff_client):
    response = staff_client.get(reverse('dashboard:product_create'))
    assert response.status_code == 200
    assert response.content.count(b'gallery-slot') == 5


def test_product_create_with_gallery_images(staff_client, category):
    data = {
        'name': 'New Gallery Product', 'category': category.pk, 'description': '',
        'price': '9.99', 'stock_quantity': '1', 'is_active': 'on',
        **_management_form_data(),
        'images-0-image': _make_uploaded_image('a.png'),
        'images-1-image': _make_uploaded_image('b.png'),
    }
    response = staff_client.post(reverse('dashboard:product_create'), data)
    assert response.status_code == 302
    product = Product.objects.get(name='New Gallery Product')
    assert product.images.count() == 2


def test_product_edit_page_shows_existing_images_with_delete_checkbox(staff_client, product):
    ProductImage.objects.create(product=product, image=_make_uploaded_image())
    response = staff_client.get(reverse('dashboard:product_edit', args=[product.pk]))
    assert response.status_code == 200
    assert b'images-0-DELETE' in response.content


def test_product_edit_adds_gallery_image(staff_client, product):
    data = {
        'name': product.name, 'category': product.category_id, 'description': '',
        'price': '9.99', 'stock_quantity': '1', 'is_active': 'on',
        **_management_form_data(),
        'images-0-image': _make_uploaded_image('new.png'),
    }
    response = staff_client.post(reverse('dashboard:product_edit', args=[product.pk]), data)
    assert response.status_code == 302
    assert product.images.count() == 1


def test_product_edit_deletes_gallery_image_via_checkbox(staff_client, product):
    image = ProductImage.objects.create(product=product, image=_make_uploaded_image())
    data = {
        'name': product.name, 'category': product.category_id, 'description': '',
        'price': '9.99', 'stock_quantity': '1', 'is_active': 'on',
        **_management_form_data(total=5, initial=1),
        'images-0-id': str(image.pk),
        'images-0-image': '',
        'images-0-DELETE': 'on',
    }
    response = staff_client.post(reverse('dashboard:product_edit', args=[product.pk]), data)
    assert response.status_code == 302
    assert not ProductImage.objects.filter(pk=image.pk).exists()


def test_product_create_rejects_more_than_five_images(staff_client, category):
    data = {
        'name': 'Overflow Product', 'category': category.pk, 'description': '',
        'price': '9.99', 'stock_quantity': '1', 'is_active': 'on',
        **_management_form_data(total=6),
    }
    for i in range(6):
        data[f'images-{i}-image'] = _make_uploaded_image(f'{i}.png')
    response = staff_client.post(reverse('dashboard:product_create'), data)
    assert response.status_code == 200
    assert not Product.objects.filter(name='Overflow Product').exists()
