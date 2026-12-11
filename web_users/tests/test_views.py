from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import resolve, reverse

from web_policies.models import Policy

from web_users.admin import CarPolicyInline, CarInline, UserPolicyInline
from web_users.models import Car, User
from web_users.views import UserListView


class InsuranceAdminTests(TestCase):
    def setUp(self):
        admin_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )
        self.client.force_login(admin_user)
        self.user = User.objects.create(
            username='ivanov',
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
        add_response = self.client.get(reverse('admin:web_users_user_add'))
        self.assertEqual(add_response.status_code, 200)
        self.assertContains(add_response, 'name="username"')
        self.assertContains(add_response, 'name="full_name"')
        self.assertContains(add_response, 'name="email"')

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


class UserListViewTests(TestCase):
    def test_user_list_uses_list_view_and_annotates_related_counts(self):
        user = User.objects.create(
            username='test-user',
            full_name='Тестовый пользователь',
        )
        url = reverse('web_users:users_list')

        self.assertIs(resolve(url).func.view_class, UserListView)
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['title'], 'Пользователи')
        self.assertEqual(response.context['users'][0].pk, user.pk)
        self.assertEqual(response.context['users'][0].cars_count, 0)
        self.assertEqual(response.context['users'][0].policies_count, 0)


class UserAccountWorkflowTests(TestCase):
    def test_registration_creates_user_with_hashed_password_and_done_page(self):
        response = self.client.post(
            reverse('web_users:register'),
            {
                'username': 'new-client',
                'full_name': 'Новый клиент',
                'email': 'new-client@example.com',
                'password1': 'Secure-password-846!',
                'password2': 'Secure-password-846!',
            },
        )

        self.assertRedirects(
            response,
            reverse('web_users:register_done'),
        )
        user = User.objects.get(username='new-client')
        self.assertTrue(user.check_password('Secure-password-846!'))
        done_response = self.client.get(reverse('web_users:register_done'))
        self.assertEqual(done_response.status_code, 200)
        self.assertContains(done_response, 'Регистрация завершена')

    def test_login_and_post_logout_update_navigation_state(self):
        user = User.objects.create_user(
            username='client',
            full_name='Клиент',
            password='Secure-password-846!',
        )

        response = self.client.post(
            reverse('web_users:login'),
            {'username': user.username, 'password': 'Secure-password-846!'},
        )
        self.assertRedirects(response, reverse('homepage:index'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

        response = self.client.post(reverse('web_users:logout'))
        self.assertRedirects(response, reverse('homepage:index'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertEqual(
            self.client.get(reverse('web_users:logout')).status_code,
            405,
        )

    def test_profile_requires_login_and_does_not_change_username(self):
        profile_url = reverse('web_users:profile')
        self.assertRedirects(
            self.client.get(profile_url),
            f"{reverse('web_users:login')}?next={profile_url}",
            fetch_redirect_response=False,
        )
        user = User.objects.create_user(
            username='client',
            full_name='Клиент',
            email='client@example.com',
            password='Secure-password-846!',
        )
        self.client.force_login(user)

        response = self.client.post(
            profile_url,
            {
                'username': 'changed-login',
                'full_name': 'Обновлённое имя',
                'email': 'updated@example.com',
            },
        )

        self.assertRedirects(response, profile_url)
        user.refresh_from_db()
        self.assertEqual(user.username, 'client')
        self.assertEqual(user.full_name, 'Обновлённое имя')
        self.assertEqual(user.email, 'updated@example.com')

    def test_password_change_requires_current_password(self):
        user = User.objects.create_user(
            username='client',
            full_name='Клиент',
            password='Old-password-846!',
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse('web_users:password_change'),
            {
                'old_password': 'Old-password-846!',
                'new_password1': 'New-password-957!',
                'new_password2': 'New-password-957!',
            },
        )

        self.assertRedirects(
            response,
            reverse('web_users:password_change_done'),
        )
        user.refresh_from_db()
        self.assertTrue(user.check_password('New-password-957!'))

    def test_password_reset_uses_configured_file_email_backend(self):
        user = User.objects.create_user(
            username='client',
            full_name='Клиент',
            email='client@example.com',
            password='Old-password-846!',
        )

        with TemporaryDirectory() as email_directory:
            with override_settings(
                EMAIL_BACKEND='django.core.mail.backends.filebased.EmailBackend',
                EMAIL_FILE_PATH=email_directory,
            ):
                response = self.client.post(
                    reverse('web_users:password_reset'),
                    {'email': user.email},
                )

            self.assertRedirects(
                response,
                reverse('web_users:password_reset_done'),
            )
            email_files = list(Path(email_directory).iterdir())
            self.assertEqual(len(email_files), 1)
            self.assertIn(
                '/users/password-reset/',
                email_files[0].read_text(),
            )

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    )
    def test_password_reset_email_and_confirm_change_password(self):
        user = User.objects.create_user(
            username='client',
            full_name='Клиент',
            email='client@example.com',
            password='Old-password-846!',
        )

        response = self.client.post(
            reverse('web_users:password_reset'),
            {'email': user.email},
        )

        self.assertRedirects(
            response,
            reverse('web_users:password_reset_done'),
        )
        self.assertEqual(len(mail.outbox), 1)
        reset_url = urlsplit(
            next(
                line for line in mail.outbox[0].body.splitlines()
                if '/users/password-reset/' in line
            ),
        ).path
        response = self.client.get(reset_url, follow=True)
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            response.request['PATH_INFO'],
            {
                'new_password1': 'New-password-957!',
                'new_password2': 'New-password-957!',
            },
        )

        self.assertEqual(response.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.check_password('New-password-957!'))
