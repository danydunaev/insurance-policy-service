from datetime import date, timedelta
from urllib.parse import unquote

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from web_users.models import Car, User

from .admin import PolicyAdmin
from .models import Policy


class PolicyAdminAndListTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )
        self.client.force_login(self.admin_user)
        self.user = User.objects.create(full_name='Петров Пётр Петрович')
        self.car = Car.objects.create(
            owner=self.user,
            license_plate='В456ГД',
            model='Тестовый автомобиль',
        )
        today = date.today()
        self.policies = [
            Policy.objects.create(
                user=self.user,
                car=self.car,
                company='Страховая А',
                policy_type='ОСАГО',
                start_date=today - timedelta(days=30),
                end_date=today + timedelta(days=90 + index),
                price=10000 + index,
            )
            for index in range(7)
        ]

    def test_policy_admin_has_search_filters_and_related_fields(self):
        model_admin = admin.site._registry[Policy]
        self.assertIsInstance(model_admin, PolicyAdmin)
        self.assertIn('user__full_name', model_admin.search_fields)
        self.assertIn('car__license_plate', model_admin.search_fields)
        self.assertIn('company', model_admin.list_filter)
        self.assertEqual(model_admin.list_select_related, ('user', 'car'))

        response = self.client.get(
            reverse('admin:web_policies_policy_changelist'),
            {'q': 'Петров'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.full_name)

    def test_policy_list_paginates_queryset_and_preserves_filters(self):
        response = self.client.get(
            reverse('web_policies:policies_list'),
            {
                'q': 'Страховая',
                'company': 'Страховая А',
                'type': 'ОСАГО',
                'sort': '-price',
                'page': '2',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_count'], 7)
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertEqual(len(response.context['policies']), 2)
        self.assertEqual(
            [policy.price for policy in response.context['policies']],
            [self.policies[1].price, self.policies[0].price],
        )
        html = unquote(response.content.decode())
        self.assertIn('q=Страховая', html)
        self.assertIn('company=Страховая А', html)

    def test_policy_list_joins_related_rows_without_n_plus_one_queries(self):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(reverse('web_policies:policies_list'))

        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(queries), 8)
        page_queries = [
            query['sql']
            for query in queries
            if 'FROM "web_policies_policy"' in query['sql']
            and 'LIMIT 5' in query['sql']
        ]
        self.assertEqual(len(page_queries), 1)
        self.assertIn('JOIN "web_users_user"', page_queries[0])
        self.assertIn('JOIN "web_users_car"', page_queries[0])

    def test_user_policy_list_uses_database_pagination(self):
        response = self.client.get(
            reverse('web_policies:by_user', args=[self.user.pk]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_count'], 7)
        self.assertEqual(len(response.context['policies']), 5)

    def test_policy_list_filters_by_owner_car_and_expiration_date(self):
        start = date.today() + timedelta(days=93)
        end = date.today() + timedelta(days=96)
        response = self.client.get(
            reverse('web_policies:policies_list'),
            {
                'user': self.user.pk,
                'car': self.car.pk,
                'end_date_from': start.isoformat(),
                'end_date_to': end.isoformat(),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_count'], 4)

    def test_policy_status_filter_distinguishes_expired_expiring_and_active(self):
        today = date.today()
        Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Страховая Б',
            policy_type='КАСКО',
            start_date=today - timedelta(days=400),
            end_date=today - timedelta(days=1),
            price=15000,
        )
        Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Страховая В',
            policy_type='КАСКО',
            start_date=today - timedelta(days=300),
            end_date=today + timedelta(days=10),
            price=16000,
        )

        for status, expected_count in (
            ('expired', 1),
            ('expiring', 1),
            ('active', 7),
        ):
            with self.subTest(status=status):
                response = self.client.get(
                    reverse('web_policies:policies_list'),
                    {'status': status},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context['total_count'], expected_count)

    def test_invalid_filter_parameters_are_displayed(self):
        response = self.client.get(
            reverse('web_policies:policies_list'),
            {
                'end_date_from': 'not-a-date',
                'end_date_to': '2026-01-01',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertContains(response, 'Проверьте параметры фильтрации')
