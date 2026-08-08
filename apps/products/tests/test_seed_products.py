from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.products.models import Category, Product


@pytest.mark.django_db
def test_seed_products_creates_requested_count(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    call_command('seed_products', count=20)
    assert Product.objects.count() == 20


@pytest.mark.django_db
def test_seed_products_sets_realistic_fields(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    call_command('seed_products', count=20)

    for product in Product.objects.all():
        assert product.name
        assert product.slug
        assert product.category_id in [c.pk for c in Category.objects.all()]
        assert product.price > 0
        assert product.description
        assert product.image


@pytest.mark.django_db
def test_seed_products_slugs_are_unique(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    call_command('seed_products', count=50)
    slugs = list(Product.objects.values_list('slug', flat=True))
    assert len(slugs) == len(set(slugs))


@pytest.mark.django_db
def test_seed_products_clear_removes_existing(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    call_command('seed_products', count=10)
    assert Product.objects.count() == 10
    call_command('seed_products', count=5, clear=True)
    assert Product.objects.count() == 5


@pytest.mark.django_db
def test_seed_products_errors_gracefully_without_categories(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    Category.objects.all().delete()
    call_command('seed_products', count=5)
    assert Product.objects.count() == 0


@pytest.mark.django_db
def test_seed_products_varies_created_at(tmp_path, settings):
    # Regression test: bulk_create's INSERT re-runs pre_save() for
    # auto_now_add/auto_now fields, which silently forces created_at back
    # to "now" on every row unless the command corrects it afterward with
    # a separate .update(). A large enough sample makes "all identical"
    # astronomically unlikely if the fix is working, and certain if it
    # regresses (bulk_create's pre_save reset makes every row exactly
    # "now" to the second in that case).
    call_command('seed_products', count=200)
    cutoff = timezone.now() - timedelta(days=14)
    older_than_14_days = Product.objects.filter(created_at__lt=cutoff).count()
    assert older_than_14_days > 0
