import re

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse


@pytest.fixture
def superuser_exists(db):
    User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.mark.django_db
def test_password_reset_full_flow(client, superuser_exists):
    user = User.objects.create_user('resetme', email='resetme@example.com', password='old-password-1')

    response = client.post(reverse('accounts:password_reset'), {'email': 'resetme@example.com'})
    assert response.status_code == 302

    assert len(mail.outbox) == 1
    body = mail.outbox[0].body
    match = re.search(r'/account/password-reset/(?P<uidb64>[\w-]+)/(?P<token>[\w-]+)/', body)
    assert match, f'No reset link found in email body: {body}'

    confirm_url = match.group(0)
    response = client.get(confirm_url)
    assert response.status_code == 302
    set_password_url = response.url

    response = client.post(set_password_url, {
        'new_password1': 'a-brand-new-password-1',
        'new_password2': 'a-brand-new-password-1',
    })
    assert response.status_code == 302

    user.refresh_from_db()
    assert user.check_password('a-brand-new-password-1')
    assert not user.check_password('old-password-1')


@pytest.mark.django_db
def test_password_reset_does_not_leak_whether_email_exists(client, superuser_exists):
    response = client.post(reverse('accounts:password_reset'), {'email': 'doesnotexist@example.com'})
    assert response.status_code == 302
    assert response.url == reverse('accounts:password_reset_done')
    assert len(mail.outbox) == 0
