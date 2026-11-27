from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from web_policies.models import Policy

from .admin import CarPolicyInline, CarInline, UserPolicyInline
from .models import Car, User


class InsuranceAdminTests(TestCase):
    def setUp(self):
        admin_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )
        self.client.force_login(admin_user)
        self.user = User.objects.create(
            full_name='Иванов Иван Иванович',
            phone='+7 900 000-00-00',
            email='ivanov@example.com',
        )
        self.car = Car.objects.create(
            owner=self.user,
            license_plate='А123БВ',
            model='Тестовый автомобиль',
        )
        self.policy = Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Страховая компания',
            policy_type='ОСАГО',
            start_date='2026-01-01',
            end_date='2027-01-01',
            price='12000.00',
        )

    def test_domain_models_are_registered_with_related_inlines(self):
        self.assertIn(User, admin.site._registry)
        self.assertIn(Car, admin.site._registry)
        self.assertIn(Policy, admin.site._registry)
        self.assertIn(CarInline, admin.site._registry[User].inlines)
        self.assertIn(UserPolicyInline, admin.site._registry[User].inlines)
        self.assertIn(CarPolicyInline, admin.site._registry[Car].inlines)

    def test_user_admin_search_and_related_records(self):
        response = self.client.get(
            reverse('admin:web_users_user_changelist'),
            {'q': 'Иванов'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.full_name)
        self.assertContains(response, str(self.user.cars.count()))

        response = self.client.get(
            reverse('admin:web_users_user_change', args=[self.user.pk]),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.car.license_plate)
        self.assertContains(response, self.policy.company)

    def test_car_admin_shows_related_policy(self):
        response = self.client.get(
            reverse('admin:web_users_car_change', args=[self.car.pk]),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.full_name)
        self.assertContains(response, self.policy.company)
