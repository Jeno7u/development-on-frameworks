PRAGMA foreign_keys = ON;
BEGIN;

CREATE TABLE IF NOT EXISTS equipment (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    inventory_number INTEGER NOT NULL CHECK (
        typeof(inventory_number) = 'integer' AND inventory_number > 0
    ),
    status TEXT NOT NULL,
    is_available INTEGER NOT NULL DEFAULT 1 CHECK (is_available IN (0, 1))
);

CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS issuances (
    id INTEGER PRIMARY KEY,
    equipment_id INTEGER NOT NULL REFERENCES equipment(id),
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    issue_date TEXT NOT NULL CHECK (date(issue_date, '+0 days') IS issue_date),
    is_returned INTEGER NOT NULL DEFAULT 0 CHECK (is_returned IN (0, 1)),
    return_date TEXT CHECK (
        return_date IS NULL OR (
            is_returned = 1
            AND date(return_date, '+0 days') IS return_date
            AND return_date >= issue_date
        )
    )
);

CREATE INDEX IF NOT EXISTS equipment_inventory_idx
    ON equipment (inventory_number);
CREATE INDEX IF NOT EXISTS issuances_equipment_date_idx
    ON issuances (equipment_id, issue_date);
CREATE INDEX IF NOT EXISTS issuances_employee_idx
    ON issuances (employee_id);

COMMIT;
