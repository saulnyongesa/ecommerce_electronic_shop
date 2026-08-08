from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import Profile
from apps.orders.models import Cart, CartItem, Order
from apps.products.models import Category, Product


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('siteadmin', 'siteadmin@example.com', 'password123')


@pytest.fixture
def category(db):
    return Category.objects.create(name='Test Accounts Category')


@pytest.fixture
def product(category):
    return Product.objects.create(
        name='Test Product', category=category, price=Decimal('20.00'), stock_quantity=10,
    )


@pytest.mark.django_db
def test_register_creates_plain_customer_account(client, superuser_exists):
    response = client.post(reverse('accounts:register'), {
        'username': 'newcustomer',
        'email': 'newcustomer@example.com',
        'password1': 'a-strong-password-1',
        'password2': 'a-strong-password-1',
    })
    assert response.status_code == 302
    user = User.objects.get(username='newcustomer')
    assert user.is_staff is False
    assert user.is_superuser is False
    assert Profile.objects.filter(user=user).exists()


@pytest.mark.django_db
def test_register_logs_in_the_new_user(client, superuser_exists):
    client.post(reverse('accounts:register'), {
        'username': 'newcustomer2',
        'email': 'newcustomer2@example.com',
        'password1': 'a-strong-password-1',
        'password2': 'a-strong-password-1',
    })
    response = client.get(reverse('accounts:profile'))
    assert response.status_code == 200


@pytest.mark.django_db
def test_login_requires_valid_credentials(client, superuser_exists):
    User.objects.create_user('existing', password='correct-password-1')
    response = client.post(reverse('accounts:login'), {
        'username': 'existing', 'password': 'wrong-password',
    })
    assert response.status_code == 200
    assert b'correct username and password' in response.content.lower()


@pytest.mark.django_db
def test_profile_requires_login(client, superuser_exists):
    response = client.get(reverse('accounts:profile'))
    assert response.status_code == 302
    assert reverse('accounts:login') in response.url


@pytest.mark.django_db
def test_profile_shows_order_history(client, superuser_exists):
    user = User.objects.create_user('shopper', password='password123')
    Profile.objects.create(user=user)
    Order.objects.create(
        user=user, customer_name='A', customer_email='a@example.com', customer_phone='1',
        shipping_address='addr', subtotal=Decimal('1'), delivery_fee=Decimal('1'), total=Decimal('2'),
    )
    client.force_login(user)
    response = client.get(reverse('accounts:profile'))
    assert response.status_code == 200
    assert b'ORD-' in response.content


@pytest.mark.django_db
def test_profile_updates_contact_info(client, superuser_exists):
    user = User.objects.create_user('shopper2', password='password123')
    Profile.objects.create(user=user)
    client.force_login(user)
    response = client.post(reverse('accounts:profile'), {
        'first_name': 'Jane',
        'last_name': 'Doe',
        'phone': '+123456789',
        'address': '123 Main St',
    })
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.first_name == 'Jane'
    assert user.profile.phone == '+123456789'


@pytest.mark.django_db
def test_login_merges_anonymous_cart(client, superuser_exists, product):
    user = User.objects.create_user('shopper3', password='password123')
    Profile.objects.create(user=user)

    client.post(reverse('orders:add_to_cart', args=[product.pk]), {'quantity': 2})

    client.post(reverse('accounts:login'), {'username': 'shopper3', 'password': 'password123'})

    user_cart = Cart.objects.get(user=user)
    assert CartItem.objects.get(cart=user_cart, product=product).quantity == 2
