"""
View-функции приложения homepage.
ПР6: HTML вынесен в шаблоны, функция page() больше не используется.
"""

from django.shortcuts import render
from django.views.generic import TemplateView

from insurance.utils import DataMixin

# ============================================================
# ВОПРОС ТАБЛИЦЫ №9: Обработка HTTP-запроса
# Путь GET /:
#   1. ROOT_URLCONF (insurance/urls.py) видит '' → include('homepage.urls')
#   2. homepage/urls.py сопоставляет '' с views.index
#   3. index(request) вызывается
#   4. index() возвращает render(request, 'homepage/index.html')
#   5. render() формирует HttpResponse с HTML
#   6. Django отдаёт HttpResponse браузеру
#
# ВОПРОС ТАБЛИЦЫ №10: Взаимодействие запроса и представления
# request — HttpRequest, создаётся Django, передаётся первым аргументом.
# Возвращать нужно HttpResponse (или его подкласс).
# Если вернуть str, будет AttributeError: 'str' object has no attribute 'get'.
# ============================================================


class HomePageView(DataMixin, TemplateView):
    """Главная страница на основе шаблона."""

    template_name = 'homepage/index.html'
    title_page = 'Главная'


def page_not_found(request, exception):
    """Собственная страница 404."""
    return render(request, 'homepage/404.html', status=404)
