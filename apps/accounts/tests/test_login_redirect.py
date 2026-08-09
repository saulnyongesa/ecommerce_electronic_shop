from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.products.models import Category, Product


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Login Redirect Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Product', category=category, price=Decimal('10.00'), stock_quantity=10,
    )


@pytest.mark.django_db
def test_login_redirects_to_next_when_present(client, superuser_exists):
    User.objects.create_user('shopper', password='password123')
    response = client.post(f"{reverse('accounts:login')}?next={reverse('orders:cart_detail')}", {
        'username': 'shopper', 'password': 'password123',
    })
    assert response.status_code == 302
    assert response.url == reverse('orders:cart_detail')


@pytest.mark.django_db
def test_login_falls_back_to_profile_without_next(client, superuser_exists):
    User.objects.create_user('shopper2', password='password123')
    response = client.post(reverse('accounts:login'), {
        'username': 'shopper2', 'password': 'password123',
    })
    assert response.status_code == 302
    assert response.url == reverse('accounts:profile')


@pytest.mark.django_db
def test_login_rejects_unsafe_next_url(client, superuser_exists):
    User.objects.create_user('shopper3', password='password123')
    response = client.post(f"{reverse('accounts:login')}?next=https://evil.example.com/", {
        'username': 'shopper3', 'password': 'password123',
    })
    assert response.status_code == 302
    assert response.url == reverse('accounts:profile')


@pytest.mark.django_db
def test_checkout_page_shows_login_prompt_for_anonymous_user(client, superuser_exists, product):
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.get(reverse('orders:checkout'))
    assert response.status_code == 200
    assert b'Log in' in response.content


@pytest.mark.django_db
def test_checkout_page_hides_login_prompt_for_authenticated_user(client, superuser_exists, product):
    user = User.objects.create_user('loggedin', password='password123')
    client.force_login(user)
    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 1})
    response = client.get(reverse('orders:checkout'))
    assert response.status_code == 200
    assert b'Have an account?' not in response.content


@pytest.mark.django_db
def test_register_redirects_to_next_when_present(client, superuser_exists):
    response = client.post(f"{reverse('accounts:register')}?next={reverse('orders:cart_detail')}", {
        'username': 'newshopper',
        'email': 'newshopper@example.com',
        'password1': 'a-strong-password-1',
        'password2': 'a-strong-password-1',
        'next': reverse('orders:cart_detail'),
    })
    assert response.status_code == 302
    assert response.url == reverse('orders:cart_detail')
