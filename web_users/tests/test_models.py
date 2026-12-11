from django.contrib.auth import get_user_model


def test_user_creation_and_hashed_password(user):
    assert user.pk is not None
    assert user.username == 'test_user'
    assert user.email == 'test_user@example.com'
    assert user.full_name == 'Тестовый клиент'
    assert user.password != 'test_password123'
    assert user.check_password('test_password123')


def test_user_string_uses_full_name(user):
    assert str(user) == user.full_name


def test_user_string_falls_back_to_username():
    user = get_user_model()(username='named_user')

    assert str(user) == 'named_user'


def test_car_is_related_to_its_owner(car, user):
    assert car.owner == user
    assert car in user.cars.all()
