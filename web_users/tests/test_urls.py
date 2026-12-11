from django.urls import reverse


def test_user_authentication_urls():
    assert reverse('web_users:login') == '/users/login/'
    assert reverse('web_users:logout') == '/users/logout/'
    assert reverse('web_users:register') == '/users/register/'
    assert reverse('web_users:profile') == '/users/profile/'
    assert reverse('web_users:password_reset') == '/users/password-reset/'
