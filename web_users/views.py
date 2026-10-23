"""View-функции приложения web_users. ПР7: данные из SQLite."""

import sqlite3

from django.shortcuts import render

DB_PATH = "data/insurance.sqlite"


def users_list(request):
    """Список пользователей с количеством их автомобилей и полисов."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    users = conn.execute(
        """
        SELECT u.id,
               u.full_name,
               u.phone,
               u.email,
               COUNT(DISTINCT c.id) AS cars_count,
               COUNT(DISTINCT p.id) AS policies_count
        FROM users u
        LEFT JOIN cars     c ON c.owner_id = u.id
        LEFT JOIN policies p ON p.user_id  = u.id
        GROUP BY u.id, u.full_name, u.phone, u.email
        ORDER BY u.full_name;
        """
    ).fetchall()

    conn.close()
    return render(request, "web_users/users_list.html", {"users": users})