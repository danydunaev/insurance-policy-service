from datetime import date, timedelta

import pytest
from django.contrib.auth import get_user_model

from web_users.models import Car
from web_policies.models import Policy


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(
        username='test_user',
        email='test_user@example.com',
        password='test_password123',
        full_name='Тестовый клиент',
    )


@pytest.fixture
def another_user(db):
    return get_user_model().objects.create_user(
        username='another_user',
        email='another_user@example.com',
        password='test_password123',
        full_name='Другой клиент',
    )


@pytest.fixture
def car(db, user):
    return Car.objects.create(
        owner=user,
        license_plate='А123БВ',
        model='Тестовый автомобиль',
    )


@pytest.fixture
def another_car(db, another_user):
    return Car.objects.create(
        owner=another_user,
        license_plate='Е456ЖЗ',
        model='Другой автомобиль',
    )


@pytest.fixture
def policy(db, user, car):
    today = date.today()
    return Policy.objects.create(
        user=user,
        car=car,
        company='Тестовая страховая',
        policy_type='ОСАГО',
        start_date=today,
        end_date=today + timedelta(days=365),
        price='12500.00',
    )


@pytest.fixture
def expired_policy(db, user, car):
    today = date.today()
    return Policy.objects.create(
        user=user,
        car=car,
        company='Тестовая страховая',
        policy_type='ОСАГО',
        start_date=today - timedelta(days=400),
        end_date=today - timedelta(days=1),
        price='12500.00',
    )


@pytest.fixture
def cancelled_policy(db, user, car):
    today = date.today()
    return Policy.objects.create(
        user=user,
        car=car,
        company='Тестовая страховая',
        policy_type='ОСАГО',
        start_date=today,
        end_date=today + timedelta(days=365),
        price='12500.00',
        is_cancelled=True,
    )


@pytest.fixture
def authenticated_client(client, user):
    client.force_login(user)
    return client
