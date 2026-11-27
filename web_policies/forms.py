from django import forms
from django.core.exceptions import ValidationError

from web_users.models import Car, User

from .models import Policy


class PolicyFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        label='Поиск',
        widget=forms.SearchInput(attrs={
            'class': 'form-control',
            'placeholder': 'Владелец, компания или госномер',
        }),
    )
    company = forms.ChoiceField(
        required=False,
        label='Компания',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    type = forms.ChoiceField(
        required=False,
        label='Тип полиса',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    user = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        label='Владелец',
        empty_label='Все владельцы',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    car = forms.ModelChoiceField(
        queryset=Car.objects.none(),
        required=False,
        label='Автомобиль',
        empty_label='Все автомобили',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    end_date_from = forms.DateField(
        required=False,
        label='Срок окончания с',
        input_formats=('%Y-%m-%d',),
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'class': 'form-control', 'type': 'date'},
        ),
    )
    end_date_to = forms.DateField(
        required=False,
        label='Срок окончания по',
        input_formats=('%Y-%m-%d',),
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'class': 'form-control', 'type': 'date'},
        ),
    )
    status = forms.ChoiceField(
        required=False,
        label='Статус',
        choices=(
            ('', 'Любой статус'),
            ('active', 'Активен'),
            ('expiring', 'Истекает'),
            ('expired', 'Истёк'),
            ('cancelled', 'Отменён'),
        ),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    sort = forms.ChoiceField(
        required=False,
        label='Сортировка',
        choices=(
            ('end_date', 'Сначала заканчивающиеся'),
            ('-end_date', 'Сначала дальние'),
            ('company', 'По компании'),
            ('price', 'Цена по возрастанию'),
            ('-price', 'Цена по убыванию'),
        ),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        companies = Policy.objects.order_by().values_list(
            'company',
            flat=True,
        ).distinct().order_by('company')
        policy_types = Policy.objects.order_by().values_list(
            'policy_type',
            flat=True,
        ).distinct().order_by('policy_type')
        self.fields['company'].choices = [
            ('', 'Все компании'),
            *((value, value) for value in companies),
        ]
        self.fields['type'].choices = [
            ('', 'Все типы'),
            *((value, value) for value in policy_types),
        ]
        self.fields['user'].queryset = User.objects.order_by('full_name')
        self.fields['car'].queryset = Car.objects.select_related(
            'owner',
        ).order_by('license_plate')

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('end_date_from')
        end = cleaned_data.get('end_date_to')
        if start and end and start > end:
            raise ValidationError(
                'Начало диапазона не может быть позже его окончания.'
            )
        return cleaned_data


class PolicyForm(forms.ModelForm):
    price = forms.DecimalField(
        label='Стоимость',
        min_value=0,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '0',
            'step': '0.01',
        }),
    )

    class Meta:
        model = Policy
        fields = (
            'user',
            'car',
            'company',
            'policy_type',
            'start_date',
            'end_date',
            'price',
        )
        widgets = {
            'user': forms.Select(attrs={'class': 'form-select'}),
            'car': forms.Select(attrs={'class': 'form-select'}),
            'company': forms.TextInput(attrs={'class': 'form-control'}),
            'policy_type': forms.TextInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'class': 'form-control', 'type': 'date'},
            ),
            'end_date': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'class': 'form-control', 'type': 'date'},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user'].queryset = User.objects.order_by('full_name')
        self.fields['car'].queryset = Car.objects.select_related(
            'owner',
        ).order_by('license_plate')

    def clean(self):
        cleaned_data = super().clean()
        user = cleaned_data.get('user')
        car = cleaned_data.get('car')
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if user and car and car.owner_id != user.pk:
            self.add_error(
                'car',
                'Выбранный автомобиль не принадлежит указанному владельцу.',
            )
        if start_date and end_date and end_date < start_date:
            self.add_error(
                'end_date',
                'Дата окончания не может быть раньше даты начала.',
            )

        return cleaned_data
