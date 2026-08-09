from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.test import RequestFactory

from apps.products.models import Category, Product, ProductView
from apps.products.tracking import record_product_view


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Tracking Category')


@pytest.fixture
def product(category):
    return Product.objects.create(name='Test Product', category=category, price=Decimal('10.00'))


def _request_with_session(rf: RequestFactory):
    request = rf.get('/')
    from django.contrib.sessions.middleware import SessionMiddleware
    SessionMiddleware(lambda r: None)(request)
    request.session.save()
    from django.contrib.auth.models import AnonymousUser
    request.user = AnonymousUser()
    return request


@pytest.mark.django_db
def test_first_view_creates_a_row(rf, product):
    request = _request_with_session(rf)
    record_product_view(request, product)
    assert ProductView.objects.filter(product=product).count() == 1


@pytest.mark.django_db
def test_repeated_view_same_session_same_day_does_not_duplicate(rf, product):
    request = _request_with_session(rf)
    record_product_view(request, product)
    record_product_view(request, product)
    record_product_view(request, product)
    assert ProductView.objects.filter(product=product).count() == 1


@pytest.mark.django_db
def test_different_sessions_count_separately(rf, product):
    request1 = _request_with_session(rf)
    request2 = _request_with_session(rf)
    record_product_view(request1, product)
    record_product_view(request2, product)
    assert ProductView.objects.filter(product=product).count() == 2


@pytest.mark.django_db
def test_authenticated_view_recorded_under_user_identity(rf, product):
    user = User.objects.create_user('viewer', password='password123')
    request = _request_with_session(rf)
    request.user = user
    record_product_view(request, product)
    view = ProductView.objects.get(product=product)
    assert view.user == user
    assert view.viewer_key == f'user:{user.pk}'


@pytest.mark.django_db
def test_same_authenticated_user_different_sessions_still_deduped(rf, product):
    user = User.objects.create_user('viewer2', password='password123')
    request1 = _request_with_session(rf)
    request1.user = user
    request2 = _request_with_session(rf)
    request2.user = user
    record_product_view(request1, product)
    record_product_view(request2, product)
    assert ProductView.objects.filter(product=product).count() == 1
