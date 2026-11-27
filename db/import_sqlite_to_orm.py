import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

import django
from django.db import transaction


BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB = BASE_DIR / "data" / "insurance.sqlite"

sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "insurance.settings")
django.setup()

from web_policies.models import Policy  # noqa: E402
from web_users.models import Car, User  # noqa: E402


def main():
    if not SOURCE_DB.exists():
        raise FileNotFoundError(f"Исходная база не найдена: {SOURCE_DB}")

    with sqlite3.connect(SOURCE_DB) as connection:
        connection.row_factory = sqlite3.Row
        users = connection.execute(
            "SELECT id, full_name, phone, email FROM users ORDER BY id"
        ).fetchall()
        cars = connection.execute(
            """
            SELECT id, owner_id, license_plate, model
            FROM cars
            ORDER BY id
            """
        ).fetchall()
        policies = connection.execute(
            """
            SELECT id, user_id, car_id, company, policy_type,
                   start_date, end_date, price
            FROM policies
            ORDER BY id
            """
        ).fetchall()

    with transaction.atomic():
        for row in users:
            User.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "full_name": row["full_name"],
                    "phone": row["phone"] or "",
                    "email": row["email"] or "",
                },
            )

        for row in cars:
            Car.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "owner_id": row["owner_id"],
                    "license_plate": row["license_plate"],
                    "model": row["model"] or "",
                },
            )

        for row in policies:
            Policy.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "user_id": row["user_id"],
                    "car_id": row["car_id"],
                    "company": row["company"],
                    "policy_type": row["policy_type"],
                    "start_date": date.fromisoformat(row["start_date"]),
                    "end_date": date.fromisoformat(row["end_date"]),
                    "price": row["price"],
                },
            )

    print("Перенос данных завершён.")
    print(f"Пользователей: {User.objects.count()}")
    print(f"Автомобилей: {Car.objects.count()}")
    print(f"Полисов: {Policy.objects.count()}")


if __name__ == "__main__":
    main()
