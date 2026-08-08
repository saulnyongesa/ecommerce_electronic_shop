import pytest
from django.contrib.auth.models import User
from django.test import RequestFactory
from django.urls import reverse

from apps.dashboard.middleware import ForceSuperuserSetupMiddleware


def _middleware():
    return ForceSuperuserSetupMiddleware(get_response=lambda request: 'OK')


@pytest.mark.django_db
def test_redirects_to_setup_when_no_superuser_exists(rf: RequestFactory):
    middleware = _middleware()
    request = rf.get('/dashboard/')
    response = middleware(request)
    assert response.status_code == 302
    assert response.url == reverse('dashboard:setup')


@pytest.mark.django_db
def test_allows_setup_url_through_when_no_superuser_exists(rf: RequestFactory):
    middleware = _middleware()
    request = rf.get(reverse('dashboard:setup'))
    response = middleware(request)
    assert response == 'OK'


@pytest.mark.django_db
def test_allows_static_and_media_through_when_no_superuser_exists(rf: RequestFactory):
    middleware = _middleware()
    request = rf.get('/static/css/main.css')
    assert middleware(request) == 'OK'
    request = rf.get('/media/branding/logo.png')
    assert middleware(request) == 'OK'


@pytest.mark.django_db
def test_passes_through_once_superuser_exists(rf: RequestFactory):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')
    middleware = _middleware()
    request = rf.get('/dashboard/')
    assert middleware(request) == 'OK'
