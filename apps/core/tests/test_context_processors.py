import pytest

from apps.core.context_processors import site_settings
from apps.core.models import SiteSettings


@pytest.mark.django_db
def test_site_settings_processor_injects_singleton(rf):
    request = rf.get('/')
    context = site_settings(request)
    assert context['site_settings'].pk == SiteSettings.load().pk
