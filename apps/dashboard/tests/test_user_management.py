import pytest
from django.contrib.auth.models import User
from django.urls import reverse


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser('admin', 'admin@example.com', 'password123')


@pytest.fixture
def staff_client(client, superuser):
    client.force_login(superuser)
    return client


def test_user_list_requires_staff(client, db):
    response = client.get(reverse('dashboard:user_list'))
    assert response.status_code == 302


def test_user_list_shows_existing_users(staff_client, superuser):
    other = User.objects.create_user('janedoe', 'jane@example.com', 'password123')
    response = staff_client.get(reverse('dashboard:user_list'))
    assert response.status_code == 200
    assert b'janedoe' in response.content
    assert other.username.encode() in response.content


def test_user_list_search_by_username(staff_client, superuser):
    User.objects.create_user('janedoe', 'jane@example.com', 'password123')
    User.objects.create_user('bobsmith', 'bob@example.com', 'password123')
    response = staff_client.get(reverse('dashboard:user_list'), {'q': 'jane'})
    content = response.content.decode()
    assert 'janedoe' in content
    assert 'bobsmith' not in content


def test_user_list_search_by_email(staff_client, superuser):
    User.objects.create_user('janedoe', 'unique-email@example.com', 'password123')
    response = staff_client.get(reverse('dashboard:user_list'), {'q': 'unique-email'})
    assert b'janedoe' in response.content


def test_user_list_filters_by_role(staff_client, superuser):
    User.objects.create_user('customerone', 'c1@example.com', 'password123', is_staff=False)
    User.objects.create_user('staffone', 's1@example.com', 'password123', is_staff=True)
    response = staff_client.get(reverse('dashboard:user_list'), {'role': 'staff'})
    content = response.content.decode()
    assert 'staffone' in content
    assert 'customerone' not in content


def test_user_list_filters_by_status(staff_client, superuser):
    User.objects.create_user('userontheactivelist', 'a@example.com', 'password123', is_active=True)
    User.objects.create_user('userontheshelvedlist', 'i@example.com', 'password123', is_active=False)
    response = staff_client.get(reverse('dashboard:user_list'), {'status': 'inactive'})
    content = response.content.decode()
    assert 'userontheshelvedlist' in content
    assert 'userontheactivelist' not in content


def test_user_create_get(staff_client):
    response = staff_client.get(reverse('dashboard:user_create'))
    assert response.status_code == 200


def test_user_create_post_creates_staff_account(staff_client):
    response = staff_client.post(reverse('dashboard:user_create'), {
        'username': 'newstaffuser', 'email': 'newstaff@example.com',
        'password1': 'a-strong-password-1', 'password2': 'a-strong-password-1',
        'is_staff': 'on',
    })
    assert response.status_code == 302
    user = User.objects.get(username='newstaffuser')
    assert user.is_staff is True
    assert user.is_superuser is False


def test_user_edit_updates_fields(staff_client):
    target = User.objects.create_user('editme', 'editme@example.com', 'password123')
    response = staff_client.post(reverse('dashboard:user_edit', args=[target.pk]), {
        'first_name': 'Edited', 'last_name': 'Name', 'email': 'edited@example.com',
        'is_active': 'on', 'is_staff': '',
    })
    assert response.status_code == 302
    target.refresh_from_db()
    assert target.first_name == 'Edited'
    assert target.email == 'edited@example.com'


def test_user_deactivate_soft_deletes(staff_client):
    target = User.objects.create_user('deactivateme', 'd@example.com', 'password123')
    response = staff_client.post(reverse('dashboard:user_deactivate', args=[target.pk]))
    assert response.status_code == 302
    target.refresh_from_db()
    assert target.is_active is False
    assert User.objects.filter(pk=target.pk).exists()


def test_user_cannot_deactivate_self(staff_client, superuser):
    response = staff_client.post(reverse('dashboard:user_deactivate', args=[superuser.pk]))
    assert response.status_code == 302
    superuser.refresh_from_db()
    assert superuser.is_active is True


def test_user_edit_modal_get_uses_minimal_template(staff_client):
    target = User.objects.create_user('modaledit', 'm@example.com', 'password123')
    response = staff_client.get(reverse('dashboard:user_edit', args=[target.pk]) + '?modal=1')
    assert response.status_code == 200
    assert b'dashboard-sidebar' not in response.content


def test_user_edit_modal_post_returns_postmessage_success(staff_client):
    target = User.objects.create_user('modaledit2', 'm2@example.com', 'password123')
    response = staff_client.post(reverse('dashboard:user_edit', args=[target.pk]), {
        'first_name': '', 'last_name': '', 'email': 'm2@example.com',
        'is_active': 'on', 'is_staff': '', 'modal': '1',
    })
    assert response.status_code == 200
    assert b'dashboard:formSuccess' in response.content
