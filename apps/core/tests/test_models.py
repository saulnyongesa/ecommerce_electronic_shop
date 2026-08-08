import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.core.models import SiteSettings


def _make_uploaded_image(name='logo.png', size=(200, 200), color='red'):
    buffer = io.BytesIO()
    Image.new('RGB', size, color).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


@pytest.mark.django_db
def test_load_creates_default_singleton():
    settings_obj = SiteSettings.load()
    assert settings_obj.pk == 1
    assert settings_obj.company_name == 'Electronic Shop'
    assert settings_obj.theme == 'light'


@pytest.mark.django_db
def test_load_returns_same_singleton_on_repeated_calls():
    first = SiteSettings.load()
    second = SiteSettings.load()
    assert first.pk == second.pk == 1
    assert SiteSettings.objects.count() == 1


@pytest.mark.django_db
def test_save_always_forces_pk_one():
    SiteSettings.load()
    duplicate = SiteSettings(pk=2, company_name='Should Collapse To One')
    duplicate.save()
    assert duplicate.pk == 1
    assert SiteSettings.objects.count() == 1


@pytest.mark.django_db
def test_uploading_logo_generates_favicon_and_webp(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    site_settings = SiteSettings.load()
    site_settings.logo = _make_uploaded_image()
    site_settings.save()

    assert site_settings.favicon
    assert site_settings.logo_webp
    assert site_settings.favicon.name.endswith('.png')
    assert site_settings.logo_webp.name.endswith('.webp')


@pytest.mark.django_db
def test_saving_without_logo_change_does_not_touch_favicon(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    site_settings = SiteSettings.load()
    site_settings.logo = _make_uploaded_image()
    site_settings.save()
    favicon_name = site_settings.favicon.name

    site_settings.bio = 'Updated bio only'
    site_settings.save()

    assert site_settings.favicon.name == favicon_name
