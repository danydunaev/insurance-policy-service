from django.urls import reverse


def test_login_page_opens(client):
    response = client.get(reverse('web_users:login'))

    assert response.status_code == 200


def test_user_can_login(client, user):
    response = client.post(
        reverse('web_users:login'),
        {'username': user.username, 'password': 'test_password123'},
    )

    assert response.status_code == 302
    assert response.wsgi_request.user.is_authenticated


def test_user_cannot_login_with_wrong_password(client, user):
    response = client.post(
        reverse('web_users:login'),
        {'username': user.username, 'password': 'wrong_password'},
    )

    assert response.status_code == 200
    assert not response.wsgi_request.user.is_authenticated


def test_user_can_logout(authenticated_client):
    response = authenticated_client.post(reverse('web_users:logout'))

    assert response.status_code == 302
    assert not response.wsgi_request.user.is_authenticated


def test_profile_uses_and_updates_current_user(authenticated_client, user):
    profile_url = reverse('web_users:profile')
    get_response = authenticated_client.get(profile_url)

    assert get_response.status_code == 200
    assert get_response.context['form'].instance == user

    response = authenticated_client.post(
        profile_url,
        {'full_name': 'Изменённый клиент', 'email': 'changed@example.com'},
    )
    user.refresh_from_db()

    assert response.status_code == 302
    assert user.full_name == 'Изменённый клиент'
    assert user.email == 'changed@example.com'
    assert user.username == 'test_user'


def test_anonymous_user_is_redirected_from_profile(client):
    response = client.get(reverse('web_users:profile'))

    assert response.status_code == 302
    assert response.url.startswith('/users/login/')
