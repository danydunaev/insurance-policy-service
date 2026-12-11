# Сервис учёта страховых полисов

## ПР9: Django ORM

В ПР9 слой прямых SQL-запросов заменён на Django ORM.

- `User` и `Car` описаны в `web_users/models.py`;
- `Policy` описан в `web_policies/models.py`;
- связи: `Car.owner -> User`, `Policy.user -> User`, `Policy.car -> Car`;
- удаление владельцев и автомобилей запрещено при наличии связанных записей (`PROTECT`);
- структура базы создаётся миграциями Django;
- исходная база ПР7 сохраняется в `data/insurance.sqlite`;
- данные перенесены в целевую Django-базу `db.sqlite3` скриптом `db/import_sqlite_to_orm.py`;
- представления используют `filter()`, `exclude()`, `get()`, `select_related()`,
  `annotate()`, `Count()`, `Sum()`, `Avg()`, `Min()`, `Max()`, поиск `icontains`,
  сортировку, защищённую от произвольных значений, и `Paginator`.

### Команды ПР9

```bash
venv/bin/python manage.py makemigrations
venv/bin/python manage.py migrate
venv/bin/python db/import_sqlite_to_orm.py
venv/bin/python manage.py check
venv/bin/python manage.py runserver
```

## ПР10: Django Admin и оптимизация ORM

Административная панель адаптирована к предметной области сервиса и доступна по адресу `/admin/`.

- Зарегистрированы модели `User`, `Car` и `Policy` с русскоязычными названиями приложений и моделей.
- Для списков настроены отображаемые поля, поиск, фильтры, сортировка и размер страницы.
- В карточках клиентов показаны связанные автомобили и полисы; в карточке автомобиля — связанные полисы.
- В списках администрирования полисов связанные пользователь и автомобиль загружаются через `select_related()`.
- Пользовательский список полисов фильтруется по владельцу, автомобилю, компании, типу полиса и сроку окончания; также доступны поиск, статусные фильтры, сортировка и пагинация через ORM. Страницы сохраняют параметры фильтрации, а ошибки некорректного диапазона дат выводятся пользователю.
- SQL списка полисов проверен через `CaptureQueriesContext`: выборка страницы выполняется одним запросом с JOIN к владельцу и автомобилю, без N+1-запросов.
- Django Admin использует пользовательскую модель Django `web_users.User`,
  унаследованную от `AbstractUser`.

Создайте административную учётную запись в локальном окружении, если её ещё нет:

```bash
venv/bin/python manage.py createsuperuser
```

Для проверки панели, связанных форм и ORM-пагинации:

```bash
venv/bin/python manage.py test web_users web_policies
venv/bin/python manage.py check
venv/bin/python -m pytest -q
```

## ПР11: Django Forms

Для создания и редактирования страховых полисов используется `PolicyForm` на
основе `ModelForm`. Форма проверяет диапазон дат, не допускает отрицательную
стоимость и связывает автомобиль только с его владельцем. Фильтры списка
полисов продолжают обрабатываться через GET.

Формы доступны по адресам `/policies/new/` и
`/policies/<id>/edit/`. Из карточки полиса его можно отменить отдельным
POST-запросом с CSRF-токеном. Отмена сохраняется в базе отдельным признаком,
а запись не удаляется. Список поддерживает фильтр отменённых полисов.
Загрузка изображений не добавлялась: в предметной области сервиса нет
сущности, для которой изображения требуются заданием.

Проверка ПР11:

```bash
venv/bin/python manage.py makemigrations --check
venv/bin/python manage.py check
venv/bin/python manage.py test web_policies
venv/bin/python -m pytest -q
```

## ПР13: Django CBV

Главная страница переведена на `TemplateView`; списки пользователей и полисов,
карточка полиса и формы его создания и редактирования реализованы на
`ListView`, `DetailView`, `CreateView` и `UpdateView`. Статистика формируется
через `TemplateView`. Общая примесь `insurance.utils.DataMixin` задаёт заголовки
страниц, дополнительный контекст и размер страницы для списков.

Фильтрация и сортировка полисов, GET-параметры, шаблоны, маршруты, ORM-загрузка
связанных записей и правила формы сохранены. Пагинацией списка теперь управляет
`ListView`; отмена полиса остаётся отдельным POST-действием без удаления записи.

Проверка ПР13:

```bash
venv/bin/python manage.py check
venv/bin/python manage.py test homepage web_users web_policies
venv/bin/python -m pytest -q
```

## ПР14: Пользовательская подсистема Django

Модель `web_users.User` наследуется от `AbstractUser` и используется Django
для аутентификации. Реализованы регистрация, вход и выход, личный профиль,
смена и восстановление пароля; письма для сброса пароля сохраняются файловым
почтовым бэкендом в `sent_emails/` (каталог исключён из Git).

Обычный пользователь видит, создаёт, изменяет и отменяет только собственные
полисы. При создании владелец назначается сервером, а идентификаторы чужих
полисов не дают доступ к просмотру или изменению. Разрешения Django
`view_policy` и `change_policy` позволяют менеджерам работать со списком
клиентских полисов; пользовательское разрешение `cancel_any_policy` позволяет
отменять полисы других клиентов. Признак менеджера отображается в навигации.

Пользовательская модель указана в `AUTH_USER_MODEL`. При первом переходе со
старой схемы клиента на эту модель сохраните резервную копию данных и
разверните чистую локальную базу: существующая база со старой таблицей
пользователей не обновляется как обычная миграция. После этого примените
миграции и создайте административную учётную запись:

```bash
venv/bin/python manage.py migrate
venv/bin/python manage.py createsuperuser
```

Проверка ПР14:

```bash
venv/bin/python manage.py check
venv/bin/python manage.py makemigrations --check --dry-run
venv/bin/python manage.py test web_users web_policies
venv/bin/python -m pytest -q
```

## ПР15: Автоматизированное тестирование

Для Django-тестов настроен `pytest-django` в `pytest.ini`; общие фикстуры
клиентов, автомобилей и полисов находятся в корневом `conftest.py`. Тесты
распределены по пакетам `homepage/tests/`, `web_users/tests/` и
`web_policies/tests/`. Вместо отсутствующих в предметной области Roomly
помещений и бронирований проверяются владельцы, автомобили и страховые полисы:
связи моделей, статусы полиса, валидация форм, маршруты, представления и
ограничение доступа к чужим записям. Существующие тесты консольного приложения
в `tests/` также входят в общий запуск.

Запуск pytest выполняет тесты с отдельной временной базой данных и не меняет
рабочую `db.sqlite3`:

```bash
venv/bin/python -m pytest --collect-only
venv/bin/python -m pytest
venv/bin/python manage.py check
venv/bin/python manage.py makemigrations --check --dry-run
```

Проверка ПР15:

```bash
venv/bin/flake8 conftest.py homepage/tests web_users/tests web_policies/tests
```

Приложение на Python для автоматизации учёта страховых полисов клиентов страховой компании. Изначально — консольное приложение (ПР1–ПР3), на ПР5 дополнено **веб-интерфейсом на Django**, на ПР6 веб-интерфейс **переведён на систему шаблонов Django**, на ПР7 данные перенесены в **реляционную базу данных SQLite**.

## Назначение

Приложение решает задачи страхового агента:
- ведение базы клиентов (владельцев автомобилей);
- учёт автомобилей, привязанных к владельцам;
- оформление и хранение страховых полисов;
- контроль сроков действия (активен / истекает / истёк);
- поиск, фильтрация и сортировка полисов;
- расчёт стоимости продления с учётом коэффициентов;
- сохранение данных между запусками программы;
- **просмотр данных через веб-интерфейс**.

## Используемые технологии

- **Python 3.10+** — язык программирования;
- **Django 5.2** — веб-фреймворк;
- **Django Template Language (DTL)** — система шаблонов;
- **HTML5** — разметка веб-страниц;
- **CSS3 и Bootstrap 5.3** — оформление страниц;
- **JavaScript** — динамическое поведение интерфейса;
- **JSON** — исходный формат данных (ПР3);
- **SQLite 3** — реляционная база данных (ПР7);
- **pytest** — автоматизированные тесты;
- **flake8** — проверка качества кода;
- **Git** — контроль версий.

## Целевая аудитория

Менеджеры страховых компаний, страховые агенты, сотрудники отделов продаж и обслуживания клиентов.

## Предметная область

Страхование автотранспорта. Учёт взаимоотношений между клиентами, их транспортными средствами и оформленными полисами ОСАГО/КАСКО.

## Основные сущности

В проекте выделены **три основные сущности**, каждая из которых представлена **классом**:

- **User** — пользователь (владелец автомобиля);
- **Car** — автомобиль;
- **Policy** — страховой полис.

Дополнительно в полисе используются **атрибуты срока действия** — `start_date` и `end_date`. Это не отдельная сущность, а часть модели `Policy`.

## Основные классы

### Класс `User` — пользователь

Объект `User` представляет владельца автомобиля.

**Атрибуты:** `id`, `full_name`, `phone`, `email`.

**Методы:** `__init__`, `__str__`, `from_data` (`@classmethod`), `to_data`.

### Класс `Car` — автомобиль

Объект `Car` представляет транспортное средство, привязанное к владельцу.

**Атрибуты:** `id`, `owner` (объект `User`), `license_plate`, `model`.

**Методы:** `__init__`, `__str__`, `from_data` (`@classmethod`), `to_data`.

### Класс `Policy` — страховой полис

Объект `Policy` связывает объекты `User` и `Car`.

**Атрибуты:** `id`, `user` (объект `User`), `car` (объект `Car`), `company`, `policy_type`, `start_date`, `end_date`, `price`.

**Методы:** `__init__`, `__str__`, `check_status()`, `calculate_renewal_price()`, `from_data` (`@classmethod`), `to_data`.

## Взаимодействие объектов

- **User (1) → (N) Car** — один владелец может иметь несколько авто.
- **User (1) → (N) Policy** — один владелец может иметь несколько полисов.
- **Car (1) → (N) Policy** — один автомобиль может быть застрахован несколько раз.

Благодаря **композиции** объект `Policy` хранит **ссылки** на объекты `User` и `Car`. Это позволяет обращаться к связанным данным напрямую:

```python
policy.user.full_name      # ФИО владельца
policy.car.license_plate   # госномер авто
```

---

## Веб-интерфейс (Django)

Веб-часть приложения реализована на Django. На ПР6 она **переведена на систему шаблонов Django**, а на ПР7 **источником данных для веб-интерфейса стала база данных SQLite** (вместо прямого чтения JSON).

### Django-проект и приложения

- **`insurance/`** — пакет настроек Django-проекта;
- **`homepage`** — приложение главной страницы;
- **`web_users`** — приложение для отображения пользователей;
- **`web_policies`** — приложение для отображения полисов и статистики.

### Страницы веб-интерфейса

| URL | Страница | View-функция | Шаблон |
|-----|----------|--------------|--------|
| `/` | Главная страница с навигацией | `homepage.views.index()` | `homepage/index.html` |
| `/users/` | Список пользователей (с кол-вом авто и полисов) | `web_users.views.users_list()` | `web_users/users_list.html` |
| `/policies/` | Список полисов с ФИО, авто и статусом | `web_policies.views.policies_list()` | `web_policies/policy_list.html` |
| `/policies/<int:policy_id>/` | Карточка полиса | `web_policies.views.policy_detail()` | `web_policies/policy_detail.html` |
| `/policies/by-user/<int:user_id>/` | Полисы конкретного пользователя | `web_policies.views.policies_by_user()` | `web_policies/policy_list.html` |
| `/policies/statistics/` | Статистика по полисам (агрегаты, GROUP BY) | `web_policies.views.statistics()` | `web_policies/statistics.html` |
| любой несуществующий | Собственная страница 404 | `homepage.views.page_not_found()` | `homepage/404.html` |

### Что реализовано в вебе (ПР5)

- ✅ Главная страница с навигацией.
- ✅ Список пользователей.
- ✅ Список полисов с цветными бейджами статуса (активен / истекает / истёк).
- ✅ Карточка полиса с полной информацией.
- ✅ Собственная страница 404.

### Что добавлено в вебе на ПР6

Веб-интерфейс переведён с формирования HTML-строк в Python-коде на **систему шаблонов Django**:

- ✅ **Базовый шаблон** `templates/base.html` с общей структурой страницы.
- ✅ **Наследование шаблонов** через `{% extends %}` и блоки `{% block title %}` / `{% block content %}`.
- ✅ **Включаемые шаблоны** `{% include %}`:
  - `templates/includes/navigation.html` — общая навигация;
  - `web_policies/includes/policy_status.html` — фрагмент статуса полиса (используется и в списке, и в карточке).
- ✅ **Передача данных через контекст** `context` в `render()`.
- ✅ **Циклы** `{% for %}` и обработка пустых коллекций `{% empty %}`.
- ✅ **Условные конструкции** `{% if %}` / `{% elif %}` / `{% else %}` для статуса полиса.
- ✅ **Именованные URL** `{% url %}` и **пространства имён** (`homepage:index`, `web_users:users_list`, `web_policies:policy_detail`).
- ✅ **Фильтры шаблонов**: `|length`, `|floatformat:2`.
- ✅ **Статические файлы**:
  - `{% load static %}` и `{% static %}`;
  - собственный CSS `homepage/static/homepage/css/style.css`;
  - собственный JS `homepage/static/homepage/js/main.js`;
  - логотип `homepage/static/homepage/img/logo.png`.
- ✅ **Собственное оформление** поверх Bootstrap.
- ✅ **Отказ от функции `page()`** — HTML больше не формируется в Python-коде веб-представлений.

### Что добавлено в вебе на ПР7 (База данных и SQL)

На ПР7 данные проекта перенесены из JSON-файлов в **реляционную базу данных SQLite**. Django ORM пока **не используется** — работа идёт напрямую через библиотеку `sqlite3` стандартной библиотеки Python.

- ✅ **Спроектирована структура БД**: таблицы `users`, `cars`, `policies` с первичными и внешними ключами.
- ✅ **Создан файл БД** `data/insurance.sqlite`.
- ✅ **Схема БД** сохранена в `sql/schema.sql` (команды `CREATE TABLE`, `FOREIGN KEY`, индексы).
- ✅ **Модуль подключения** `db/database.py` (с `PRAGMA foreign_keys = ON` и `row_factory = sqlite3.Row`).
- ✅ **Скрипт переноса данных** `db/import_json.py` (чтение JSON → `executemany` → `commit`).
- ✅ **Файл SQL-запросов** `sql/queries.sql` содержит 12 запросов:
  - выборка списков (SELECT);
  - фильтрация (WHERE);
  - соединение таблиц (JOIN);
  - агрегатные функции (COUNT, SUM, AVG, MIN, MAX);
  - группировка (GROUP BY) и фильтрация групп (HAVING);
  - подзапрос (NOT IN).
- ✅ **Параметризованные запросы** — значения передаются через `?`, f-строки для SQL не используются.
- ✅ **Django-представления получают данные из SQLite** и передают их в существующие шаблоны.
- ✅ **Новые страницы**: статистика по полисам и полисы конкретного пользователя.
- ✅ **Навигация обновлена** — добавлен раздел «Статистика».

---

## База данных (ПР7)

### Структура БД

Файл базы данных: `data/insurance.sqlite`.

| Таблица | Поля | Ключи |
|---------|------|-------|
| `users` | `id`, `full_name`, `phone`, `email` | PK: `id` |
| `cars` | `id`, `owner_id`, `license_plate`, `model` | PK: `id`, FK: `owner_id → users.id` |
| `policies` | `id`, `user_id`, `car_id`, `company`, `policy_type`, `start_date`, `end_date`, `price` | PK: `id`, FK: `user_id → users.id`, FK: `car_id → cars.id` |

### Файлы, связанные с БД

- **`sql/schema.sql`** — команды создания таблиц и индексов.
- **`sql/queries.sql`** — 12 SQL-запросов проекта с комментариями.
- **`db/database.py`** — функция `get_connection()` для подключения к SQLite.
- **`db/import_json.py`** — скрипт переноса данных из JSON в SQLite.
- **`data/insurance.sqlite`** — сам файл базы данных (создаётся командами).

### Создание БД и импорт данных

Выполняется из корня проекта:

```bash
# 1. Создать пустой файл БД
python -c "import sqlite3; sqlite3.connect('data/insurance.sqlite').close()"

# 2. Применить схему
python -c "import sqlite3; conn=sqlite3.connect('data/insurance.sqlite'); conn.executescript(open('sql/schema.sql', encoding='utf-8').read()); conn.commit(); conn.close()"

# 3. Перенести данные из JSON
python -m db.import_json
```

После этого БД готова к работе, а Django-страницы начнут отдавать данные из SQLite.

### Примеры SQL-запросов

**JOIN (полная информация о полисе):**

```sql
SELECT p.id, p.company, p.policy_type, p.price,
       u.full_name AS user_name,
       c.license_plate AS car_plate
FROM policies p
JOIN users u ON p.user_id = u.id
JOIN cars  c ON p.car_id  = c.id
WHERE p.id = ?;
```

**Агрегаты (общая статистика):**

```sql
SELECT COUNT(*) AS total_policies,
       SUM(price) AS total_price,
       AVG(price) AS avg_price,
       MIN(price) AS min_price,
       MAX(price) AS max_price
FROM policies;
```

**GROUP BY (по компаниям):**

```sql
SELECT company,
       COUNT(*)   AS cnt,
       SUM(price) AS total
FROM policies
GROUP BY company
ORDER BY total DESC;
```

**HAVING (пользователи с >1 полисом):**

```sql
SELECT u.full_name,
       COUNT(p.id) AS policies_count
FROM users u
JOIN policies p ON p.user_id = u.id
GROUP BY u.id, u.full_name
HAVING COUNT(p.id) > 1;
```

---

## Возможности приложения

### Консольная версия (`python main.py`)

- **Пользователи:** добавление, поиск по ФИО, просмотр списка.
- **Автомобили:** добавление с привязкой к владельцу, поиск по госномеру.
- **Полисы:** добавление, проверка дубликатов, поиск по владельцу.
- **Проверка статуса полиса:** активен / истекает (≤30 дней) / истёк.
- **Расчёт стоимости продления:** скидка 10% за безаварийность, надбавка 30% для водителей младше 25 лет.
- **Фильтрация:** полисы, истекающие в ближайшие 30 дней.
- **Сортировка** полисов по цене.
- **Хранение данных** в JSON-файлах.

### Веб-версия (`python manage.py runserver`)

- Просмотр списка пользователей (с количеством авто и полисов).
- Просмотр списка полисов с ФИО, авто и цветными статусами.
- Просмотр карточки конкретного полиса.
- Просмотр полисов конкретного пользователя по его ID.
- Просмотр статистики по полисам (общая, по типу, по компаниям).
- Навигация между разделами.
- Обработка ошибки 404.
- Отображение текущего года в подвале через JS.

---

## Структура проекта

```
insurance-policy-service/
├── manage.py                    # Django: управление проектом
├── main.py                      # консольная версия (ПР3)
├── storage.py                   # JSON ↔ объекты
├── utils.py                     # безопасный ввод
│
├── insurance/                   # Django-проект (настройки)
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── templates/                   # ШАБЛОНЫ УРОВНЯ ПРОЕКТА (ПР6)
│   ├── base.html                # базовый шаблон
│   └── includes/
│       └── navigation.html      # общая навигация
│
├── homepage/                    # Django-приложение «главная»
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── migrations/
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   ├── templates/
│   │   └── homepage/
│   │       ├── index.html       # главная страница
│   │       └── 404.html         # собственная страница 404
│   └── static/
│       └── homepage/
│           ├── css/
│           │   └── style.css    # собственный CSS
│           ├── js/
│           │   └── main.js      # собственный JavaScript
│           └── img/
│               └── logo.png     # логотип
│
├── web_users/                   # Django-приложение «пользователи»
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── migrations/
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   └── templates/
│       └── web_users/
│           └── users_list.html  # список пользователей
│
├── web_policies/                # Django-приложение «полисы»
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── migrations/
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   └── templates/
│       └── web_policies/
│           ├── policy_list.html     # список полисов
│           ├── policy_detail.html   # карточка полиса
│           ├── statistics.html      # статистика (ПР7)
│           └── includes/
│               └── policy_status.html  # фрагмент статуса
│
├── models/                      # классы предметной области (ПР3)
│   ├── __init__.py
│   ├── users.py
│   ├── cars.py
│   └── policies.py
│
├── sql/                         # SQL-файлы (ПР7)
│   ├── schema.sql               # схема БД
│   └── queries.sql              # SQL-запросы проекта
│
├── db/                          # Работа с БД (ПР7)
│   ├── __init__.py
│   ├── database.py              # подключение к SQLite
│   └── import_json.py           # импорт JSON → SQLite
│
├── data/
│   ├── users.json
│   ├── cars.json
│   ├── policies.json
│   └── insurance.sqlite         # База данных (ПР7)
│
├── tests/
│   ├── test_users.py
│   ├── test_cars.py
│   └── test_policies.py
│
├── requirements.txt             # зависимости (Django, pytest, flake8)
├── pytest.ini
├── .flake8
├── .gitignore
└── README.md
```

---

## Назначение модулей

### Консольная часть (ПР3)

- **`main.py`** — точка входа консольного приложения, меню.
- **`models/users.py`** — класс `User` + функции работы с пользователями.
- **`models/cars.py`** — класс `Car` + функции работы с автомобилями.
- **`models/policies.py`** — класс `Policy` + функции работы с полисами.
- **`storage.py`** — загрузка и сохранение данных (JSON ↔ объекты).
- **`utils.py`** — функции безопасного ввода.

### Веб-часть (ПР5–ПР7)

- **`insurance/settings.py`** — настройки Django: приложения, шаблоны (`DIRS`), статика, язык, часовой пояс.
- **`insurance/urls.py`** — корневая маршрутизация, обработчик 404.
- **`homepage/views.py`** — функции `index()` и `page_not_found()`.
- **`web_users/views.py`** — функция `users_list()` (получает данные из SQLite).
- **`web_policies/views.py`** — функции `policies_list()`, `policy_detail()`, `policies_by_user()`, `statistics()` (все получают данные из SQLite).

### Шаблоны (ПР6)

- **`templates/base.html`** — общая HTML-структура: `<head>`, подключение CSS, навигация, подвал, блоки `title` и `content`.
- **`templates/includes/navigation.html`** — общая навигация (используется через `{% include %}`).
- **`homepage/templates/homepage/index.html`** — главная страница.
- **`homepage/templates/homepage/404.html`** — страница 404.
- **`web_users/templates/web_users/users_list.html`** — список пользователей.
- **`web_policies/templates/web_policies/policy_list.html`** — список полисов.
- **`web_policies/templates/web_policies/policy_detail.html`** — карточка полиса.
- **`web_policies/templates/web_policies/statistics.html`** — статистика (ПР7).
- **`web_policies/templates/web_policies/includes/policy_status.html`** — фрагмент статуса полиса.

### Модули БД (ПР7)

- **`sql/schema.sql`** — SQL-команды создания таблиц и индексов.
- **`sql/queries.sql`** — SQL-запросы проекта с комментариями.
- **`db/database.py`** — функция `get_connection()`; включает `PRAGMA foreign_keys = ON` и `row_factory = sqlite3.Row`.
- **`db/import_json.py`** — перенос данных из JSON в SQLite (с `executemany`, `commit`, `rollback`).

---

## Формат хранения данных

### JSON-файлы (ПР3, сохранены как исходные данные)

- **`data/users.json`** — список пользователей.
- **`data/cars.json`** — список автомобилей.
- **`data/policies.json`** — список полисов (хранятся `user_id`, `car_id`).

### SQLite (ПР7, используется веб-интерфейсом)

- **`data/insurance.sqlite`** — реляционная база данных с таблицами `users`, `cars`, `policies`.

JSON-файлы остаются в проекте как предыдущая реализация предметной области и исходные данные, из которых выполняется однократный импорт в SQLite.

---

## Требования

- Python 3.10+
- Django 5.2
- pytest
- flake8
- SQLite (входит в стандартную библиотеку Python)

## Установка зависимостей

```bash
python3 -m venv venv
source venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
```

## Запуск приложения

### Веб-версия (Django)

```bash
python manage.py migrate       # применить миграции Django (один раз)
python manage.py runserver
```

Откройте в браузере: **http://127.0.0.1:8000/**

> **Важно:** перед первым запуском веб-версии убедитесь, что создана БД и импортированы данные (см. раздел «Создание БД и импорт данных»).

### Консольная версия

```bash
python main.py
```

После запуска откроется меню с 12 действиями. Данные автоматически сохраняются при выходе (`0`).

## Запуск тестов

```bash
pytest -v
```

Все тесты должны завершиться успешно.

## Проверка качества кода

```bash
flake8
```

Если замечаний нет — команда не выводит ничего. Каталог `venv/` исключён из проверки через `.flake8`.

## Проверка конфигурации Django

```bash
python manage.py check
```

Должно вывести: `System check identified no issues (0 silenced).`

---

## Использованные возможности Python

- **Классы и объекты** — `User`, `Car`, `Policy`.
- **Конструктор `__init__`** и **`__str__`** у каждого класса.
- **Композиция** — `Policy` содержит ссылки на `User` и `Car`.
- **`@classmethod`** — `from_data()` для загрузки объектов из JSON.
- **Аннотации типов** — у всех функций и методов.
- **Docstring** — у всех функций и методов.
- **Коллекции** — `list[User]`, `list[Car]`, `list[Policy]`.
- **Циклы** — `for`, `while`.
- **Исключения** — `try/except` в `utils.py` и `storage.py`.
- **Контекстные менеджеры** — `with open(...)`.
- **Lambda-функции** — ключ сортировки.
- **Работа с датами** — модуль `datetime`.
- **Библиотека `sqlite3`** — подключение к SQLite, `cursor`, `execute`, `executemany`, `fetchall`, `row_factory` (ПР7).

## Использованные возможности Django

### Базовые (ПР5)

- **Django-проект** и **Django-приложения**.
- **Маршрутизация URL** двух уровней (`include()`).
- **View-функции** — обработка HTTP-запросов.
- **HttpResponse** с кодами статуса (200, 404).
- **Динамические URL** — конвертер `<int:policy_id>`.
- **Обработчик `handler404`** — собственная страница ошибки.
- **HTML + Bootstrap 5.3** — оформление страниц.
- **Навигация** между страницами.

### Django Template Language (ПР6)

- **Базовый шаблон** `base.html`.
- **Наследование шаблонов**: `{% extends "base.html" %}`.
- **Блоки**: `{% block title %}`, `{% block content %}`.
- **Включаемые шаблоны**: `{% include "..." %}`.
- **Передача данных через контекст**: `render(request, "...", context)`.
- **Вывод значений**: `{{ policy.id }}`, `{{ policy.user_name }}`.
- **Условия**: `{% if %}`, `{% elif %}`, `{% else %}`, `{% endif %}`.
- **Циклы**: `{% for %}`, `{% empty %}`, `{% endfor %}`.
- **Именованные URL**: `{% url 'web_policies:policy_detail' policy.id %}`.
- **Пространства имён**: `app_name = 'web_policies'`.
- **Фильтры**: `|length`, `|floatformat:2`.
- **Статические файлы**: `{% load static %}`, `{% static '...' %}`.

### Интеграция с SQL (ПР7)

- **Получение данных из SQLite в Django-представлениях** через `sqlite3`.
- **Использование `sqlite3.Row`** для доступа к полям результата по именам.
- **Параметризованные запросы** через `?`.
- **Отображение связанных данных** (JOIN) в шаблонах.
- **Страница статистики** на основе агрегатов и GROUP BY.

---

## План развития

- **ПР6:** Django ORM, база данных (вместо JSON). ✅ *Заменено на Django Templates (по заданию)*
- **ПР7:** SQLite + SQL + `sqlite3`. ✅ *Выполнено*
- **ПР8:** Django ORM и модели Django (переход от прямого SQL).
- **ПР9:** формы, добавление и редактирование через веб.
- **ПР10:** аутентификация, REST API с Django REST Framework.

---

## Статус выполнения

- [x] ПР1. Начальная реализация проекта
- [x] ПР2. Коллекции, модули, JSON, тесты
- [x] ПР3. Объектно-ориентированная модель
- [x] ПР5. Django: HTTP, URL, view, веб-страницы
- [x] ПР6. Django Templates: base.html, extends, include, контекст, циклы, условия, фильтры, именованные URL, static-файлы
- [x] ПР7. SQLite + SQL: схема БД, перенос данных из JSON, 12 SQL-запросов, получение результатов в Django-представлениях, страницы статистики и полисов пользователя
- [ ] ПР8. Django ORM и модели Django
- [ ] ПР9. Формы и редактирование
- [ ] ПР10. Аутентификация, REST API
```