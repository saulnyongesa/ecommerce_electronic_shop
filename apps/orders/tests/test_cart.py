from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.test import RequestFactory

from apps.orders.cart import get_or_create_cart, merge_session_cart_into_user_cart
from apps.orders.models import Cart, CartItem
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


@pytest.mark.django_db
def test_merge_session_cart_moves_items_into_new_user_cart(rf, product):
    request = _request_with_session(rf)
    anon_cart = get_or_create_cart(request)
    CartItem.objects.create(cart=anon_cart, product=product, quantity=2)

    user = User.objects.create_user('merger1', password='password123')
    merge_session_cart_into_user_cart(request, user)

    user_cart = Cart.objects.get(user=user)
    assert user_cart.items.get(product=product).quantity == 2
    assert not Cart.objects.filter(pk=anon_cart.pk).exists()


@pytest.mark.django_db
def test_merge_session_cart_combines_quantities_for_same_product(rf, product):
    user = User.objects.create_user('merger2', password='password123')
    user_cart = Cart.objects.create(user=user)
    CartItem.objects.create(cart=user_cart, product=product, quantity=1)

    request = _request_with_session(rf)
    anon_cart = get_or_create_cart(request)
    CartItem.objects.create(cart=anon_cart, product=product, quantity=2)

    merge_session_cart_into_user_cart(request, user)

    user_cart.refresh_from_db()
    assert user_cart.items.get(product=product).quantity == 3
    assert not Cart.objects.filter(pk=anon_cart.pk).exists()


@pytest.mark.django_db
def test_merge_session_cart_is_noop_when_no_anonymous_cart(rf):
    request = _request_with_session(rf)
    user = User.objects.create_user('merger3', password='password123')
    merge_session_cart_into_user_cart(request, user)
    assert not Cart.objects.filter(user=user).exists()
