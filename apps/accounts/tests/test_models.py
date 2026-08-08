import pytest
from django.contrib.auth.models import User

from apps.accounts.models import Profile


@pytest.mark.django_db
def test_profile_defaults():
    user = User.objects.create_user('shopper', password='password123')
    profile = Profile.objects.create(user=user)
    assert profile.two_fa_enabled is False
    assert profile.phone == ''
    assert profile.address == ''


@pytest.mark.django_db
def test_profile_one_to_one_with_user():
    user = User.objects.create_user('shopper2', password='password123')
    profile = Profile.objects.create(user=user)
    assert user.profile == profile


@pytest.mark.django_db
def test_profile_str_uses_username():
    user = User.objects.create_user('shopper3', password='password123')
    profile = Profile.objects.create(user=user)
    assert str(profile) == 'shopper3'
