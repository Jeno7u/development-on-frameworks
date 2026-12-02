-- Параметры ? привязываются по порядку, указанному в комментариях.
-- Этот файл используется Django напрямую и служит перечнем запросов.

-- name: equipment_list
-- 1. Каталог оборудования в порядке инвентарных номеров.
SELECT id, name, inventory_number, status, is_available
FROM equipment
ORDER BY inventory_number, id;

-- name: issuance_list
-- 2. Журнал выдач с оборудованием и сотрудниками.
SELECT i.id, i.issue_date, i.is_returned, e.name AS equipment_name,
       p.name AS employee_name
FROM issuances AS i
JOIN equipment AS e ON e.id = i.equipment_id
JOIN employees AS p ON p.id = i.employee_id
ORDER BY i.issue_date DESC, i.id DESC;

-- name: equipment_detail
-- 3. Карточка оборудования. Параметр: идентификатор.
SELECT id, name, inventory_number, status, is_available
FROM equipment
WHERE id = ?;

-- name: equipment_by_inventory
-- 4. Поиск по инвентарному номеру. Параметр: номер.
SELECT id, name, inventory_number, status, is_available
FROM equipment
WHERE inventory_number = ?
ORDER BY id;

-- name: active_issuances
-- 5. Активные выдачи с оборудованием и сотрудниками.
SELECT i.id, i.issue_date, i.is_returned, e.name AS equipment_name,
       p.name AS employee_name
FROM issuances AS i
JOIN equipment AS e ON e.id = i.equipment_id
JOIN employees AS p ON p.id = i.employee_id
WHERE i.is_returned = 0
ORDER BY i.issue_date DESC, i.id DESC;

-- name: issuance_detail
-- 6. Карточка выдачи со связанными данными. Параметр: идентификатор.
SELECT i.id, i.issue_date, i.is_returned, i.return_date,
       e.id AS equipment_id, e.name AS equipment_name,
       p.name AS employee_name, p.email AS employee_email
FROM issuances AS i
JOIN equipment AS e ON e.id = i.equipment_id
JOIN employees AS p ON p.id = i.employee_id
WHERE i.id = ?;

-- name: availability_on_date
-- 7. Свободное оборудование и позиции с неопределенной доступностью.
-- Параметры: выбранная дата и сегодняшняя дата (ГГГГ-ММ-ДД).
WITH search(selected_date, today) AS (VALUES (?, ?)),
availability AS (
    SELECT e.id, e.name, e.inventory_number, e.status,
        CASE
            WHEN EXISTS (
                SELECT 1
                FROM issuances AS i
                WHERE i.equipment_id = e.id
                  AND i.issue_date <= search.selected_date
                  AND (i.is_returned = 0 OR i.return_date > search.selected_date)
            ) THEN 'issued'
            WHEN search.selected_date < search.today AND EXISTS (
                SELECT 1
                FROM issuances AS i
                WHERE i.equipment_id = e.id
                  AND i.issue_date <= search.selected_date
                  AND i.is_returned = 1 AND i.return_date IS NULL
            ) THEN 'unknown'
            ELSE 'available'
        END AS availability_status
    FROM equipment AS e
    CROSS JOIN search
)
SELECT id, name, inventory_number, status, availability_status
FROM availability
WHERE availability_status IN ('available', 'unknown')
ORDER BY inventory_number, id;

-- name: issuance_totals
-- 8. Всего, выдано и возвращено за весь период.
SELECT COUNT(*) AS total,
       COUNT(CASE WHEN is_returned = 0 THEN 1 END) AS active,
       COUNT(CASE WHEN is_returned = 1 THEN 1 END) AS returned
FROM issuances;

-- name: issuances_by_equipment
-- 9. Выдачи по оборудованию, включая позиции с нулем выдач.
SELECT e.id, e.inventory_number, e.name,
       COUNT(i.id) AS issuance_count
FROM equipment AS e
LEFT JOIN issuances AS i ON i.equipment_id = e.id
GROUP BY e.id, e.inventory_number, e.name
ORDER BY issuance_count DESC, e.inventory_number, e.id;

-- name: issuances_by_employee
-- 10. Выдачи по сотрудникам. Параметр: минимальное количество выдач.
SELECT p.id, p.name, COUNT(i.id) AS issuance_count
FROM employees AS p
LEFT JOIN issuances AS i ON i.employee_id = p.id
GROUP BY p.id, p.name
HAVING COUNT(i.id) >= ?
ORDER BY issuance_count DESC, p.name, p.id;
