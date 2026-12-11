from datetime import date, timedelta

import pytest


@pytest.mark.parametrize(
    ('days_until_end', 'expected_status'),
    (
        (31, 'активен'),
        (30, 'истекает'),
        (0, 'истекает'),
        (-1, 'истёк'),
    ),
)
def test_policy_status_by_expiration_date(
    policy,
    days_until_end,
    expected_status,
):
    today = date.today()
    policy.end_date = today + timedelta(days=days_until_end)

    assert policy.get_status(today=today) == expected_status


def test_cancelled_policy_status_takes_precedence(cancelled_policy):
    assert cancelled_policy.get_status() == 'отменён'


def test_policy_relations_and_string_representation(policy, user, car):
    assert policy.user == user
    assert policy.car == car
    assert str(policy) == f'Полис №{policy.pk} — {policy.company}'
