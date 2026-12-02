"""Создать таблицы и перенести исходные записи из JSON в SQLite."""
import json
from contextlib import closing

from .database import DATA_DIR, SQL_DIR, get_connection


def load_records(filename):
    """Прочитать список ПР3 или словарь записей ПР2."""
    records = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
    if isinstance(records, dict):
        return list(records.values())
    if isinstance(records, list):
        return records
    raise ValueError(f"{filename}: ожидается список или словарь записей")


def import_json():
    """Добавить новые идентификаторы одной транзакцией."""
    equipment = load_records("equipment.json")
    employees = load_records("employees.json")
    issuances = load_records("issuances.json")
    employee_ids = {}
    for employee in employees:
        employee_ids.setdefault(employee["name"], employee["id"])

    with closing(get_connection()) as connection:
        connection.executescript(
            (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
        )
        try:
            connection.executemany(
                """
                INSERT INTO equipment (id, name, inventory_number, status,
                                       is_available)
                VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING
                """,
                [
                    (
                        item["id"],
                        item["name"],
                        item["inventory_number"],
                        item["status"],
                        int(item.get("is_available", True)),
                    )
                    for item in equipment
                ],
            )
            connection.executemany(
                """
                INSERT INTO employees (id, name, email)
                VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING
                """,
                [
                    (item["id"], item["name"], item["email"])
                    for item in employees
                ],
            )
            connection.executemany(
                """
                INSERT INTO issuances (
                    id, equipment_id, employee_id, issue_date,
                    is_returned, return_date
                )
                VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING
                """,
                [
                    (
                        item["id"],
                        item["equipment_id"],
                        item["employee_id"] if "employee_id" in item
                        else employee_ids[item["employee"]],
                        item["issue_date"] if "issue_date" in item
                        else item["date"],
                        int(item.get("is_returned", False)),
                        item.get("return_date"),
                    )
                    for item in issuances
                ],
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise


if __name__ == "__main__":
    import_json()
