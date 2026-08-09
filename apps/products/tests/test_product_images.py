import io
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.products.models import Category, Product, ProductImage


def _make_uploaded_image(name='gallery.png', color='blue'):
    buffer = io.BytesIO()
    Image.new('RGB', (50, 50), color).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Gallery Test Category')


@pytest.fixture
def product(category):
    return Product.objects.create(name='Gallery Test Product', category=category, price=Decimal('9.99'))


@pytest.mark.django_db
def test_product_image_belongs_to_product(product):
    image = ProductImage.objects.create(product=product, image=_make_uploaded_image())
    assert image in product.images.all()


@pytest.mark.django_db
def test_product_images_ordered_by_position(product):
    second = ProductImage.objects.create(product=product, image=_make_uploaded_image('b.png'), position=2)
    first = ProductImage.objects.create(product=product, image=_make_uploaded_image('a.png'), position=1)
    assert list(product.images.all()) == [first, second]


@pytest.mark.django_db
def test_deleting_product_deletes_its_images(product):
    ProductImage.objects.create(product=product, image=_make_uploaded_image())
    product.delete()
    assert ProductImage.objects.count() == 0
