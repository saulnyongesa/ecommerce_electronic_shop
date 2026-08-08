import pytest

from apps.products.context_processors import nav_categories
from apps.products.models import Category


@pytest.mark.django_db
def test_nav_categories_processor_returns_all_categories(rf):
    request = rf.get('/')
    context = nav_categories(request)
    assert list(context['nav_categories']) == list(Category.objects.all())
