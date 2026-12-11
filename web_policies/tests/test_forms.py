from datetime import date, timedelta

from web_policies.forms import PolicyForm


def test_policy_form_accepts_valid_data(user, car):
    today = date.today()
    form = PolicyForm(
        user=user,
        data={
            'car': car.pk,
            'company': 'Тестовая страховая',
            'policy_type': 'ОСАГО',
            'start_date': today.isoformat(),
            'end_date': (today + timedelta(days=365)).isoformat(),
            'price': '12500.00',
        },
    )

    assert form.is_valid(), form.errors
    assert form.cleaned_data['car'] == car
    assert form.cleaned_data['price'] == 12500


def test_policy_form_rejects_car_owned_by_another_user(user, another_car):
    today = date.today()
    form = PolicyForm(
        user=user,
        data={
            'car': another_car.pk,
            'company': 'Тестовая страховая',
            'policy_type': 'ОСАГО',
            'start_date': today.isoformat(),
            'end_date': (today + timedelta(days=365)).isoformat(),
            'price': '12500.00',
        },
    )

    assert not form.is_valid()
    assert 'car' in form.errors


def test_policy_form_rejects_end_date_before_start_date(user, car):
    today = date.today()
    form = PolicyForm(
        user=user,
        data={
            'car': car.pk,
            'company': 'Тестовая страховая',
            'policy_type': 'ОСАГО',
            'start_date': (today + timedelta(days=2)).isoformat(),
            'end_date': today.isoformat(),
            'price': '12500.00',
        },
    )

    assert not form.is_valid()
    assert 'end_date' in form.errors


def test_policy_form_rejects_negative_price(user, car):
    today = date.today()
    form = PolicyForm(
        user=user,
        data={
            'car': car.pk,
            'company': 'Тестовая страховая',
            'policy_type': 'ОСАГО',
            'start_date': today.isoformat(),
            'end_date': (today + timedelta(days=365)).isoformat(),
            'price': '-1.00',
        },
    )

    assert not form.is_valid()
    assert 'price' in form.errors
