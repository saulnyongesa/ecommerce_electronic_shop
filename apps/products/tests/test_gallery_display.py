import io
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.products.models import Category, Product, ProductImage


def _make_uploaded_image(name='gallery.png', color='purple'):
    buffer = io.BytesIO()
    Image.new('RGB', (50, 50), color).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


@pytest.fixture
def superuser_exists(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.mark.django_db
def test_product_detail_shows_gallery_thumbnails(client, superuser_exists):
    category = Category.objects.create(name='Gallery Display Category')
    product = Product.objects.create(name='Gallery Display Product', category=category, price=Decimal('9.99'))
    ProductImage.objects.create(product=product, image=_make_uploaded_image())
    response = client.get(reverse('products:product_detail', args=[product.slug]))
    assert response.status_code == 200
    assert b'product-gallery-thumb' in response.content


@pytest.mark.django_db
def test_product_detail_without_gallery_images_has_no_thumbnails(client, superuser_exists):
    category = Category.objects.create(name='No Gallery Category')
    product = Product.objects.create(name='No Gallery Product', category=category, price=Decimal('9.99'))
    response = client.get(reverse('products:product_detail', args=[product.slug]))
    assert response.status_code == 200
    assert b'product-gallery-thumb' not in response.content
