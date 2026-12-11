from datetime import date, timedelta
import re
from urllib.parse import unquote

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import resolve, reverse

from web_users.models import Car, User

from web_policies.admin import PolicyAdmin
from web_policies.models import Policy
from web_policies.views import (
    PoliciesByUserView,
    PolicyCreateView,
    PolicyDetailView,
    PolicyListView,
    PolicyStatisticsView,
    PolicyUpdateView,
)


class PolicyAdminAndListTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )
        self.client.force_login(self.admin_user)
        self.user = User.objects.create(
            username='petrov',
            full_name='Петров Пётр Петрович',
        )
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

    def test_policy_list_handles_invalid_page_numbers(self):
        url = reverse('web_policies:policies_list')

        for page, expected_page in (('invalid', 1), ('99', 2)):
            with self.subTest(page=page):
                response = self.client.get(url, {'page': page})

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context['page_obj'].number, expected_page)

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

    def test_policy_list_filters_by_car_and_expiration_date(self):
        start = date.today() + timedelta(days=93)
        end = date.today() + timedelta(days=96)
        response = self.client.get(
            reverse('web_policies:policies_list'),
            {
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

    def test_policy_pages_use_class_based_views_and_mixin_titles(self):
        routes = (
            (
                reverse('web_policies:policies_list'),
                PolicyListView,
                'Полисы',
            ),
            (
                reverse('web_policies:by_user', args=[self.user.pk]),
                PoliciesByUserView,
                'Полисы владельца',
            ),
            (
                reverse('web_policies:statistics'),
                PolicyStatisticsView,
                'Статистика по полисам',
            ),
            (
                reverse('web_policies:policy_create'),
                PolicyCreateView,
                'Создание полиса',
            ),
            (
                reverse('web_policies:policy_detail', args=[self.policies[0].pk]),
                PolicyDetailView,
                f'Полис №{self.policies[0].pk}',
            ),
            (
                reverse('web_policies:policy_edit', args=[self.policies[0].pk]),
                PolicyUpdateView,
                'Редактирование полиса',
            ),
        )

        for url, view_class, title in routes:
            with self.subTest(url=url):
                self.assertIs(resolve(url).func.view_class, view_class)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context['title'], title)


class PolicyFormWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            username='ivanov',
            full_name='Иванов Иван Иванович',
        )
        self.client.force_login(self.user)
        self.car = Car.objects.create(
            owner=self.user,
            license_plate='А123БВ',
            model='Тестовый автомобиль',
        )
        self.other_user = User.objects.create(
            username='sidorov',
            full_name='Сидоров Сидор Сидорович',
        )
        self.other_car = Car.objects.create(
            owner=self.other_user,
            license_plate='Е456ЖЗ',
            model='Другой автомобиль',
        )
        self.today = date.today()

    def form_data(self, **overrides):
        data = {
            'car': self.car.pk,
            'company': 'Страховая компания',
            'policy_type': 'ОСАГО',
            'start_date': self.today.isoformat(),
            'end_date': (self.today + timedelta(days=365)).isoformat(),
            'price': '12500.00',
        }
        data.update(overrides)
        return data

    def test_create_policy_with_valid_model_form(self):
        url = reverse('web_policies:policy_create')
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, 'csrfmiddlewaretoken')

        response = self.client.post(url, self.form_data())

        self.assertEqual(response.status_code, 302)
        policy = Policy.objects.get()
        self.assertEqual(policy.user, self.user)
        self.assertEqual(policy.car, self.car)
        self.assertEqual(policy.price, 12500)
        self.assertRedirects(
            response,
            reverse('web_policies:policy_detail', args=[policy.pk]),
        )

    def test_owner_is_taken_from_authenticated_user_not_post_data(self):
        response = self.client.post(
            reverse('web_policies:policy_create'),
            self.form_data(user=self.other_user.pk),
        )

        self.assertEqual(response.status_code, 302)
        policy = Policy.objects.get()
        self.assertEqual(policy.user, self.user)

    def test_policy_form_rejects_invalid_dates_price_and_owner_car_pair(self):
        url = reverse('web_policies:policy_create')
        invalid_data = (
            self.form_data(
                start_date=(self.today + timedelta(days=2)).isoformat(),
                end_date=self.today.isoformat(),
            ),
            self.form_data(price='-1.00'),
            self.form_data(car=self.other_car.pk),
        )

        for data in invalid_data:
            with self.subTest(data=data):
                response = self.client.post(url, data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].errors)
                self.assertEqual(Policy.objects.count(), 0)

    def test_edit_policy_updates_existing_record(self):
        policy = Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Старая компания',
            policy_type='ОСАГО',
            start_date=self.today,
            end_date=self.today + timedelta(days=100),
            price=10000,
        )

        response = self.client.post(
            reverse('web_policies:policy_edit', args=[policy.pk]),
            self.form_data(company='Новая компания', price='15000.00'),
        )

        self.assertEqual(response.status_code, 302)
        policy.refresh_from_db()
        self.assertEqual(policy.company, 'Новая компания')
        self.assertEqual(policy.price, 15000)

    def test_cancellation_is_post_only_and_preserves_policy(self):
        policy = Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Страховая компания',
            policy_type='ОСАГО',
            start_date=self.today,
            end_date=self.today + timedelta(days=365),
            price=12500,
        )
        cancel_url = reverse('web_policies:policy_cancel', args=[policy.pk])

        self.assertEqual(self.client.get(cancel_url).status_code, 405)
        response = self.client.post(cancel_url)

        self.assertEqual(response.status_code, 302)
        policy.refresh_from_db()
        self.assertTrue(policy.is_cancelled)
        self.assertEqual(policy.get_status(), 'отменён')
        self.assertEqual(Policy.objects.count(), 1)
        self.assertEqual(
            self.client.get(
                reverse('web_policies:policies_list'),
                {'status': 'cancelled'},
            ).context['total_count'],
            1,
        )
        self.assertEqual(
            self.client.get(
                reverse('web_policies:policies_list'),
                {'status': 'active'},
            ).context['total_count'],
            0,
        )

    def test_policy_cancellation_form_enforces_csrf(self):
        policy = Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Страховая компания',
            policy_type='ОСАГО',
            start_date=self.today,
            end_date=self.today + timedelta(days=365),
            price=12500,
        )
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        detail = client.get(
            reverse('web_policies:policy_detail', args=[policy.pk]),
        )
        cancel_url = reverse('web_policies:policy_cancel', args=[policy.pk])

        self.assertEqual(detail.status_code, 200)
        self.assertEqual(client.post(cancel_url).status_code, 403)
        token = re.search(
            r'name="csrfmiddlewaretoken" value="([^"]+)"',
            detail.content.decode(),
        ).group(1)

        response = client.post(cancel_url, HTTP_X_CSRFTOKEN=token)

        self.assertEqual(response.status_code, 302)
        policy.refresh_from_db()
        self.assertTrue(policy.is_cancelled)

    def test_users_cannot_access_another_users_policy(self):
        other_policy = Policy.objects.create(
            user=self.other_user,
            car=self.other_car,
            company='Другая страховая',
            policy_type='ОСАГО',
            start_date=self.today,
            end_date=self.today + timedelta(days=365),
            price=12500,
        )

        self.assertEqual(
            self.client.get(
                reverse('web_policies:policy_detail', args=[other_policy.pk]),
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                reverse('web_policies:policy_edit', args=[other_policy.pk]),
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse('web_policies:policy_cancel', args=[other_policy.pk]),
            ).status_code,
            404,
        )
        other_policy.refresh_from_db()
        self.assertFalse(other_policy.is_cancelled)

    def test_policy_list_and_owner_list_only_show_current_users_policies(self):
        own_policy = Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Моя страховая',
            policy_type='ОСАГО',
            start_date=self.today,
            end_date=self.today + timedelta(days=365),
            price=12500,
        )
        other_policy = Policy.objects.create(
            user=self.other_user,
            car=self.other_car,
            company='Чужая страховая',
            policy_type='КАСКО',
            start_date=self.today,
            end_date=self.today + timedelta(days=365),
            price=15000,
        )

        response = self.client.get(reverse('web_policies:policies_list'))
        self.assertEqual(response.context['total_count'], 1)
        self.assertEqual(response.context['policies'][0], own_policy)
        self.assertNotContains(response, other_policy.company)
        self.assertEqual(
            self.client.get(
                reverse('web_policies:by_user', args=[self.other_user.pk]),
            ).status_code,
            404,
        )

    def test_unauthenticated_policy_operations_redirect_to_login(self):
        policy = Policy.objects.create(
            user=self.user,
            car=self.car,
            company='Страховая компания',
            policy_type='ОСАГО',
            start_date=self.today,
            end_date=self.today + timedelta(days=365),
            price=12500,
        )
        client = Client()
        protected_urls = (
            reverse('web_policies:policies_list'),
            reverse('web_policies:policy_create'),
            reverse('web_policies:policy_detail', args=[policy.pk]),
            reverse('web_policies:policy_edit', args=[policy.pk]),
        )

        for url in protected_urls:
            with self.subTest(url=url):
                response = client.get(url)
                self.assertRedirects(
                    response,
                    f"{reverse('web_users:login')}?next={url}",
                    fetch_redirect_response=False,
                )

        self.assertEqual(
            client.get(reverse('web_policies:statistics')).status_code,
            200,
        )
        response = client.post(
            reverse('web_policies:policy_cancel', args=[policy.pk]),
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Policy.objects.get(pk=policy.pk).is_cancelled)

    def test_manager_permissions_allow_cross_owner_access_and_cancellation(self):
        manager = User.objects.create_user(
            username='manager',
            full_name='Менеджер',
            password='manager-password',
        )
        permissions = Permission.objects.filter(
            content_type__app_label='web_policies',
            codename__in=(
                'view_policy',
                'change_policy',
                'cancel_any_policy',
            ),
        )
        group = Group.objects.create(name='Менеджеры страхования')
        group.permissions.set(permissions)
        manager.groups.add(group)
        other_policy = Policy.objects.create(
            user=self.other_user,
            car=self.other_car,
            company='Другая страховая',
            policy_type='ОСАГО',
            start_date=self.today,
            end_date=self.today + timedelta(days=365),
            price=12500,
        )
        self.client.force_login(manager)

        response = self.client.get(reverse('web_policies:policies_list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_count'], 1)
        self.assertTrue(response.context['is_policy_manager'])
        self.assertEqual(
            self.client.get(
                reverse('web_policies:policy_edit', args=[other_policy.pk]),
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                reverse('web_policies:policy_cancel', args=[other_policy.pk]),
            ).status_code,
            302,
        )
        other_policy.refresh_from_db()
        self.assertTrue(other_policy.is_cancelled)
