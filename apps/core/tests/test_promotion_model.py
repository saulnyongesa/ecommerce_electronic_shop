from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core.models import Promotion


@pytest.mark.django_db
def test_current_returns_none_when_no_promotions():
    assert Promotion.current() is None


@pytest.mark.django_db
def test_current_returns_active_promotion_with_no_dates():
    promo = Promotion.objects.create(title='Sale', is_active=True)
    assert Promotion.current() == promo


@pytest.mark.django_db
def test_current_excludes_inactive_promotion():
    Promotion.objects.create(title='Sale', is_active=False)
    assert Promotion.current() is None


@pytest.mark.django_db
def test_current_excludes_promotion_not_yet_started():
    now = timezone.now()
    Promotion.objects.create(title='Future Sale', is_active=True, start_at=now + timedelta(days=1))
    assert Promotion.current() is None


@pytest.mark.django_db
def test_current_excludes_expired_promotion():
    now = timezone.now()
    Promotion.objects.create(title='Past Sale', is_active=True, end_at=now - timedelta(days=1))
    assert Promotion.current() is None


@pytest.mark.django_db
def test_current_includes_promotion_within_date_window():
    now = timezone.now()
    promo = Promotion.objects.create(
        title='Live Sale', is_active=True,
        start_at=now - timedelta(days=1), end_at=now + timedelta(days=1),
    )
    assert Promotion.current() == promo


@pytest.mark.django_db
def test_current_returns_most_recently_created_when_multiple_active():
    older = Promotion.objects.create(title='Older Sale', is_active=True)
    newer = Promotion.objects.create(title='Newer Sale', is_active=True)
    assert Promotion.current() == newer
    assert older  # keep reference, avoid unused-var lint
