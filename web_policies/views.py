"""View-функции приложения web_policies. ПР7: данные из SQLite."""

import sqlite3
from datetime import date

from django.shortcuts import render

DB_PATH = "data/insurance.sqlite"


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def policies_list(request):
    """Список всех полисов с именами владельцев и авто."""
    conn = _connect()
    policies = conn.execute(
        """
        SELECT p.id,
               p.company,
               p.policy_type,
               p.start_date,
               p.end_date,
               p.price,
               u.full_name     AS user_name,
               c.license_plate AS car_plate,
               c.model         AS car_model
        FROM policies p
        JOIN users u ON p.user_id = u.id
        JOIN cars  c ON p.car_id  = c.id
        ORDER BY p.end_date;
        """
    ).fetchall()
    conn.close()

    # Для шаблона заранее посчитаем статус
    today = date.today().isoformat()
    result = []
    for row in policies:
        policy = dict(row)
        if row["end_date"] < today:
            policy["status"] = "истёк"
        else:
            # дней до окончания
            from datetime import datetime
            days_left = (
                datetime.strptime(row["end_date"], "%Y-%m-%d").date()
                - date.today()
            ).days
            policy["status"] = "истекает" if days_left <= 30 else "активен"
        result.append(policy)

    return render(request, "web_policies/policy_list.html", {"policies": result})


def policy_detail(request, policy_id):
    """Карточка полиса по id."""
    conn = _connect()
    row = conn.execute(
        """
        SELECT p.id,
               p.company,
               p.policy_type,
               p.start_date,
               p.end_date,
               p.price,
               u.full_name     AS user_name,
               u.phone         AS user_phone,
               u.email         AS user_email,
               c.license_plate AS car_plate,
               c.model         AS car_model
        FROM policies p
        JOIN users u ON p.user_id = u.id
        JOIN cars  c ON p.car_id  = c.id
        WHERE p.id = ?;
        """,
        [policy_id],
    ).fetchone()
    conn.close()

    policy = dict(row) if row else None
    return render(
        request,
        "web_policies/policy_detail.html",
        {"policy": policy},
        status=404 if policy is None else 200,
    )


def policies_by_user(request, user_id: int):
    """Полисы выбранного пользователя (параметризованный запрос)."""
    conn = _connect()
    rows = conn.execute(
        """
        SELECT p.id, p.company, p.policy_type, p.start_date, p.end_date, p.price
        FROM policies p
        WHERE p.user_id = ?
        ORDER BY p.start_date DESC;
        """,
        [user_id],
    ).fetchall()
    conn.close()

    return render(
        request,
        "web_policies/policy_list.html",
        {"policies": [dict(r) for r in rows]},
    )


def statistics(request):
    """Страница статистики: количество и сумма по компаниям + общая статистика."""
    conn = _connect()

    general = dict(conn.execute(
        """
        SELECT COUNT(*) AS total_policies,
               SUM(price) AS total_price,
               AVG(price) AS avg_price,
               MIN(price) AS min_price,
               MAX(price) AS max_price
        FROM policies;
        """
    ).fetchone() or {})

    by_company = [dict(r) for r in conn.execute(
        """
        SELECT company,
               COUNT(*)   AS cnt,
               SUM(price) AS total
        FROM policies
        GROUP BY company
        ORDER BY total DESC;
        """
    ).fetchall()]

    by_type = [dict(r) for r in conn.execute(
        """
        SELECT policy_type, COUNT(*) AS cnt
        FROM policies
        GROUP BY policy_type;
        """
    ).fetchall()]

    conn.close()
    return render(
        request,
        "web_policies/statistics.html",
        {
            "general": general,
            "by_company": by_company,
            "by_type": by_type,
        },
    )