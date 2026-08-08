from django.urls import reverse


def test_home_page_loads(client):
    response = client.get(reverse('home'))
    assert response.status_code == 200


def test_home_page_shows_categories(client):
    response = client.get(reverse('home'))
    content = response.content.decode()
    assert 'Phones' in content
    assert 'Computers' in content
    assert 'Spare Parts' in content
