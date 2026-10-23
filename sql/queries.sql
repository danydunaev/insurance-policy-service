-- =============================================
-- Сервис учёта страховых полисов: SQL-запросы
-- =============================================


-- ============================================
-- ВИД 1. ВЫБОРКА СПИСКОВ (SELECT)
-- ============================================

-- 1. Список всех пользователей
SELECT id, full_name, phone, email
FROM users
ORDER BY full_name;

-- 2. Список всех полисов с именами владельцев и авто
SELECT p.id,
       p.company,
       p.policy_type,
       p.start_date,
       p.end_date,
       p.price,
       u.full_name   AS user_name,
       c.license_plate AS car_plate,
       c.model       AS car_model
FROM policies p
JOIN users u ON p.user_id = u.id
JOIN cars  c ON p.car_id  = c.id
ORDER BY p.end_date;


-- ============================================
-- ВИД 2. ФИЛЬТРАЦИЯ (WHERE)
-- ============================================

-- 3. Полисы конкретного пользователя (по id)
SELECT id, company, policy_type, price
FROM policies
WHERE user_id = ?
ORDER BY start_date DESC;

-- 4. Полисы, срок действия которых истёк
SELECT p.id,
       p.end_date,
       u.full_name AS user_name,
       c.license_plate
FROM policies p
JOIN users u ON p.user_id = u.id
JOIN cars  c ON p.car_id  = c.id
WHERE p.end_date < ?
ORDER BY p.end_date;


-- ============================================
-- ВИД 3. СОЕДИНЕНИЕ ТАБЛИЦ (JOIN)
-- ============================================

-- 5. Полная информация о полисе по id (карточка)
SELECT p.id,
       p.company,
       p.policy_type,
       p.start_date,
       p.end_date,
       p.price,
       u.full_name    AS user_name,
       u.phone        AS user_phone,
       u.email        AS user_email,
       c.license_plate AS car_plate,
       c.model        AS car_model
FROM policies p
JOIN users u ON p.user_id = u.id
JOIN cars  c ON p.car_id  = c.id
WHERE p.id = ?;

-- 6. Пользователи и количество их автомобилей
SELECT u.id,
       u.full_name,
       COUNT(c.id) AS cars_count
FROM users u
LEFT JOIN cars c ON c.owner_id = u.id
GROUP BY u.id, u.full_name
ORDER BY cars_count DESC;


-- ============================================
-- ВИД 4. АГРЕГАТНЫЕ ФУНКЦИИ (COUNT, SUM, AVG, MIN, MAX)
-- ============================================

-- 7. Общая статистика по полисам
SELECT COUNT(*)                  AS total_policies,
       SUM(price)                AS total_price,
       AVG(price)                AS avg_price,
       MIN(price)                AS min_price,
       MAX(price)                AS max_price
FROM policies;

-- 8. Количество полисов по типу (ОСАГО / КАСКО)
SELECT policy_type, COUNT(*) AS cnt
FROM policies
GROUP BY policy_type;


-- ============================================
-- ВИД 5. ГРУППИРОВКА (GROUP BY) + HAVING
-- ============================================

-- 9. Статистика по компаниям: количество и сумма
SELECT company,
       COUNT(*)     AS cnt,
       SUM(price)   AS total
FROM policies
GROUP BY company
ORDER BY total DESC;

-- 10. Пользователи с более чем одним полисом
SELECT u.full_name,
       COUNT(p.id) AS policies_count
FROM users u
JOIN policies p ON p.user_id = u.id
GROUP BY u.id, u.full_name
HAVING COUNT(p.id) > 1
ORDER BY policies_count DESC;


-- ============================================
-- ДОПОЛНИТЕЛЬНЫЕ
-- ============================================

-- 11. Автомобили без полисов
SELECT c.id, c.license_plate, c.model
FROM cars c
WHERE c.id NOT IN (SELECT car_id FROM policies);

-- 12. Полисы, заканчивающиеся в ближайшие 30 дней от заданной даты
SELECT p.id, p.end_date, u.full_name, c.license_plate
FROM policies p
JOIN users u ON p.user_id = u.id
JOIN cars  c ON p.car_id  = c.id
WHERE p.end_date BETWEEN ? AND ?
ORDER BY p.end_date;