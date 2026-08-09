import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from apps.core.models import Promotion


@pytest.fixture
def superuser_exists(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.mark.django_db
def test_home_shows_active_promotion(client, superuser_exists):
    Promotion.objects.create(title='Big Sale Event', description='Everything must go', is_active=True)
    response = client.get(reverse('home'))
    assert response.status_code == 200
    assert b'Big Sale Event' in response.content


@pytest.mark.django_db
def test_home_falls_back_to_discovery_cta_when_no_promotion(client, superuser_exists):
    response = client.get(reverse('home'))
    assert response.status_code == 200
    content = response.content.decode()
    assert 'Most Viewed' in content or 'Best Sellers' in content
