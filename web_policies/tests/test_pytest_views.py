from datetime import date, timedelta

from django.urls import reverse

from web_policies.models import Policy


def test_policy_list_contains_only_current_users_policies(
    authenticated_client,
    policy,
    another_user,
    another_car,
):
    other_policy = Policy.objects.create(
        user=another_user,
        car=another_car,
        company='Чужая страховая',
        policy_type='КАСКО',
        start_date=date.today(),
        end_date=date.today() + timedelta(days=365),
        price='15000.00',
    )

    response = authenticated_client.get(
        reverse('web_policies:policies_list'),
    )

    assert response.status_code == 200
    assert list(response.context['policies']) == [policy]
    assert other_policy not in response.context['policies']


def test_policy_detail_opens_for_owner(authenticated_client, policy):
    response = authenticated_client.get(
        reverse('web_policies:policy_detail', args=(policy.pk,)),
    )

    assert response.status_code == 200
    assert response.context['policy'] == policy


def test_anonymous_user_is_redirected_from_policy_list(client):
    response = client.get(reverse('web_policies:policies_list'))

    assert response.status_code == 302
    assert response.url.startswith('/users/login/')


def test_policy_statistics_remains_public(client, db):
    response = client.get(reverse('web_policies:statistics'))

    assert response.status_code == 200
