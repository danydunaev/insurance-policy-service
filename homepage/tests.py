from django.test import TestCase
from django.urls import resolve, reverse

from .views import HomePageView


class HomePageViewTests(TestCase):
    def test_homepage_uses_template_view_and_data_mixin_title(self):
        url = reverse('homepage:index')

        self.assertIs(resolve(url).func.view_class, HomePageView)
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['title'], 'Главная')
        self.assertContains(response, '<title>Главная — Страховые полисы</title>')
