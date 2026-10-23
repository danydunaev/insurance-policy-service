"""Перенос данных из JSON-файлов в SQLite."""

import json

from db.database import get_connection

USERS_FILE = "data/users.json"
CARS_FILE = "data/cars.json"
POLICIES_FILE = "data/policies.json"


def load_json(filename: str):
    with open(filename, encoding="utf-8") as file:
        return json.load(file)


def import_users(conn) -> None:
    users = load_json(USERS_FILE)
    conn.executemany(
        """
        INSERT INTO users (id, full_name, phone, email)
        VALUES (?, ?, ?, ?)
        """,
        [
            (u["id"], u["full_name"], u.get("phone"), u.get("email"))
            for u in users
        ],
    )


def import_cars(conn) -> None:
    cars = load_json(CARS_FILE)
    conn.executemany(
        """
        INSERT INTO cars (id, owner_id, license_plate, model)
        VALUES (?, ?, ?, ?)
        """,
        [
            (c["id"], c["owner_id"], c["license_plate"], c.get("model"))
            for c in cars
        ],
    )


def import_policies(conn) -> None:
    policies = load_json(POLICIES_FILE)
    conn.executemany(
        """
        INSERT INTO policies
            (id, user_id, car_id, company, policy_type,
             start_date, end_date, price)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                p["id"],
                p["user_id"],
                p["car_id"],
                p["company"],
                p["policy_type"],
                p["start_date"],
                p["end_date"],
                float(p["price"]),
            )
            for p in policies
        ],
    )


def main() -> None:
    conn = get_connection()
    try:
        # очищаем, чтобы можно было перезапускать скрипт
        conn.execute("DELETE FROM policies")
        conn.execute("DELETE FROM cars")
        conn.execute("DELETE FROM users")

        import_users(conn)
        import_cars(conn)
        import_policies(conn)
        conn.commit()
        print("[OK] Данные импортированы")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()