import pytest
from django.contrib.auth.models import User
from django.urls import reverse


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.mark.django_db
def test_home_page_loads(client, superuser_exists):
    response = client.get(reverse('home'))
    assert response.status_code == 200


@pytest.mark.django_db
def test_home_page_shows_categories(client, superuser_exists):
    response = client.get(reverse('home'))
    content = response.content.decode()
    assert 'Phones' in content
    assert 'Computers' in content
    assert 'Spare Parts' in content


@pytest.mark.django_db
def test_home_page_redirects_to_setup_before_superuser_exists(client):
    response = client.get(reverse('home'))
    assert response.status_code == 302
    assert response.url == reverse('dashboard:setup')
