import pytest
from django.core.exceptions import ValidationError

from apps.core.models import SiteSettings


@pytest.mark.django_db
def test_default_colors_match_existing_brand_palette():
    settings_obj = SiteSettings.load()
    assert settings_obj.menu_color == '#0BA84A'
    assert settings_obj.footer_color == '#14181C'
    assert settings_obj.button_color == '#0BA84A'


@pytest.mark.django_db
def test_invalid_hex_color_is_rejected():
    settings_obj = SiteSettings.load()
    settings_obj.menu_color = 'not-a-color'
    with pytest.raises(ValidationError):
        settings_obj.full_clean()


@pytest.mark.django_db
def test_valid_hex_color_passes_validation():
    settings_obj = SiteSettings.load()
    settings_obj.menu_color = '#FF00AA'
    settings_obj.full_clean()
