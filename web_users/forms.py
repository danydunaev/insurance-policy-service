from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Логин'
        self.fields['password'].label = 'Пароль'


class CustomUserCreationForm(UserCreationForm):
    full_name = forms.CharField(label='ФИО')
    email = forms.EmailField(
        required=True,
        label='Электронная почта',
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'full_name', 'email')


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('full_name', 'email')
        labels = {
            'full_name': 'ФИО',
            'email': 'Электронная почта',
        }
