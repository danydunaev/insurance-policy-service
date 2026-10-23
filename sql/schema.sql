-- =============================================
-- Сервис учёта страховых полисов: схема БД
-- =============================================

CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY,
    full_name   TEXT NOT NULL,
    phone       TEXT,
    email       TEXT
);

CREATE TABLE IF NOT EXISTS cars (
    id              INTEGER PRIMARY KEY,
    owner_id        INTEGER NOT NULL,
    license_plate   TEXT NOT NULL,
    model           TEXT,
    FOREIGN KEY (owner_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS policies (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL,
    car_id      INTEGER NOT NULL,
    company     TEXT NOT NULL,
    policy_type TEXT NOT NULL,
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    price       REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (car_id)  REFERENCES cars(id)
);

CREATE INDEX IF NOT EXISTS idx_policies_user ON policies(user_id);
CREATE INDEX IF NOT EXISTS idx_policies_car  ON policies(car_id);
CREATE INDEX IF NOT EXISTS idx_cars_owner    ON cars(owner_id);