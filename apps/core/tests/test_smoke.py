from django.conf import settings


def test_settings_load():
    assert settings.INSTALLED_APPS
    assert 'rest_framework' in settings.INSTALLED_APPS


def test_core_app_installed():
    assert 'apps.core' in settings.INSTALLED_APPS
