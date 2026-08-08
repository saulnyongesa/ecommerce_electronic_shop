from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.test import RequestFactory

from apps.orders.cart import get_or_create_cart
from apps.orders.models import Cart
from apps.products.models import Category, Product


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Cart Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Product', category=category, price=Decimal('10.00'), stock_quantity=10,
    )


def _request_with_session(rf: RequestFactory):
    request = rf.get('/')
    from django.contrib.sessions.middleware import SessionMiddleware
    SessionMiddleware(lambda r: None)(request)
    request.session.save()
    from django.contrib.auth.models import AnonymousUser
    request.user = AnonymousUser()
    return request


@pytest.mark.django_db
def test_get_or_create_cart_creates_anonymous_session_cart(rf):
    request = _request_with_session(rf)
    cart = get_or_create_cart(request)
    assert cart.session_key == request.session.session_key
    assert cart.user is None


@pytest.mark.django_db
def test_get_or_create_cart_returns_same_cart_for_same_session(rf):
    request = _request_with_session(rf)
    first = get_or_create_cart(request)
    second = get_or_create_cart(request)
    assert first.pk == second.pk


@pytest.mark.django_db
def test_get_or_create_cart_uses_user_when_authenticated(rf):
    request = _request_with_session(rf)
    request.user = User.objects.create_user('shopper', password='password123')
    cart = get_or_create_cart(request)
    assert cart.user == request.user


@pytest.mark.django_db
def test_get_or_create_cart_returns_same_cart_across_sessions_for_same_user(rf):
    user = User.objects.create_user('shopper2', password='password123')

    request1 = _request_with_session(rf)
    request1.user = user
    cart1 = get_or_create_cart(request1)

    request2 = _request_with_session(rf)
    request2.user = user
    cart2 = get_or_create_cart(request2)

    assert cart1.pk == cart2.pk
    assert Cart.objects.filter(user=user).count() == 1
