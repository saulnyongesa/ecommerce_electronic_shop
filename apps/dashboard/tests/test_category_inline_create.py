import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.products.models import Category


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


def test_category_create_modal_get_uses_minimal_template(staff_client):
    response = staff_client.get(reverse('dashboard:category_create') + '?modal=1')
    assert response.status_code == 200
    assert b'dashboard-sidebar' not in response.content


def test_category_create_modal_post_success_returns_postmessage_relay(staff_client):
    response = staff_client.post(reverse('dashboard:category_create'), {
        'name': 'Modal Category', 'icon': 'bi-box', 'modal': '1',
    })
    assert response.status_code == 200
    assert b'category-created' in response.content
    category = Category.objects.get(name='Modal Category')
    assert str(category.pk).encode() in response.content or f'id: {category.pk}'.encode() in response.content


def test_category_create_non_modal_post_still_redirects(staff_client):
    response = staff_client.post(reverse('dashboard:category_create'), {
        'name': 'Full Page Category', 'icon': 'bi-box',
    })
    assert response.status_code == 302
    assert response.url == reverse('dashboard:category_list')


def test_product_form_shows_new_category_trigger(staff_client):
    response = staff_client.get(reverse('dashboard:product_create'))
    assert response.status_code == 200
    assert b'data-modal-url' in response.content
    assert b'category_create' in response.content or b'/dashboard/categories/new/' in response.content
