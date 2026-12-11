from web_users.forms import CustomUserCreationForm, UserProfileForm


def test_registration_form_saves_user_with_hashed_password(db):
    form = CustomUserCreationForm(data={
        'username': 'new-client',
        'full_name': 'Новый клиент',
        'email': 'new-client@example.com',
        'password1': 'Unique-Form-Password-928!',
        'password2': 'Unique-Form-Password-928!',
    })

    assert form.is_valid(), form.errors
    user = form.save()

    assert user.full_name == 'Новый клиент'
    assert user.check_password('Unique-Form-Password-928!')
    assert user.password != 'Unique-Form-Password-928!'


def test_registration_form_rejects_mismatched_passwords(db):
    form = CustomUserCreationForm(data={
        'username': 'new-client',
        'full_name': 'Новый клиент',
        'email': 'new-client@example.com',
        'password1': 'Unique-Form-Password-928!',
        'password2': 'Different-Password-482!',
    })

    assert not form.is_valid()
    assert form.errors


def test_registration_form_rejects_existing_username(user):
    form = CustomUserCreationForm(data={
        'username': user.username,
        'full_name': 'Другой клиент',
        'email': 'another@example.com',
        'password1': 'Unique-Form-Password-928!',
        'password2': 'Unique-Form-Password-928!',
    })

    assert not form.is_valid()
    assert 'username' in form.errors


def test_profile_form_updates_only_editable_fields(user):
    form = UserProfileForm(
        instance=user,
        data={
            'username': 'changed_username',
            'full_name': 'Обновлённое имя',
            'email': 'updated@example.com',
        },
    )

    assert form.is_valid(), form.errors
    updated_user = form.save()

    assert updated_user.full_name == 'Обновлённое имя'
    assert updated_user.email == 'updated@example.com'
    assert updated_user.username == 'test_user'
    assert 'username' not in form.fields
