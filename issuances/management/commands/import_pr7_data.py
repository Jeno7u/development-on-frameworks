"""Перенос исходных данных из отдельной SQLite-базы ПР7."""
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from equipment.models import Equipment
from issuances.models import Employee, Issuance


class Command(BaseCommand):
    help = "Перенести данные из SQLite ПР7 в таблицы Django ORM."

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            type=Path,
            default=settings.BASE_DIR / "data" / "equipment.sqlite",
            help="Путь к исходной SQLite-базе ПР7.",
        )

    def handle(self, *args, **options):
        uri = Path(options["source"]).resolve().as_uri() + "?mode=ro"
        try:
            with closing(sqlite3.connect(uri, uri=True)) as source:
                source.row_factory = sqlite3.Row
                source.execute("BEGIN")
                if source.execute("PRAGMA foreign_key_check").fetchone():
                    raise CommandError(
                        "В исходной базе нарушены внешние ключи."
                    )
                rows_by_model = self.read_source(source)
            results = self.write_destination(rows_by_model)
        except (sqlite3.Error, IntegrityError, ValueError) as error:
            raise CommandError(f"Данные ПР7 не перенесены. {error}") from error

        for model, total, created in results:
            self.stdout.write(
                f"{model}: обработано {total}, создано {created}"
            )

    def read_source(self, source):
        equipment = [
            dict(row, is_available=bool(row["is_available"]))
            for row in source.execute(
                "SELECT id, name, inventory_number, status, is_available "
                "FROM equipment ORDER BY id"
            )
        ]
        employees = [
            dict(row)
            for row in source.execute(
                "SELECT id, name, email FROM employees ORDER BY id"
            )
        ]
        issuances = [
            dict(
                id=row["id"],
                equipment_id=row["equipment_id"],
                employee_id=row["employee_id"],
                issue_date=date.fromisoformat(row["issue_date"]),
                status=(Issuance.Status.COMPLETED if row["is_returned"]
                        else Issuance.Status.ACTIVE),
                return_date=(
                    date.fromisoformat(row["return_date"])
                    if row["return_date"] is not None
                    else None
                ),
            )
            for row in source.execute(
                "SELECT id, equipment_id, employee_id, issue_date, "
                "is_returned, return_date FROM issuances ORDER BY id"
            )
        ]
        return [
            (Equipment, equipment),
            (Employee, employees),
            (Issuance, issuances),
        ]

    @transaction.atomic
    def write_destination(self, rows_by_model):
        results = []
        for model, rows in rows_by_model:
            created_count = 0
            for row in rows:
                fields = row.copy()
                pk = fields.pop("id")
                obj, created = model.objects.get_or_create(
                    pk=pk, defaults=fields
                )
                if not created and any(
                    getattr(obj, field) != value
                    for field, value in fields.items()
                ):
                    raise CommandError(
                        f"Конфликт данных для {model.__name__} #{pk}. "
                        "Перенос отменён."
                    )
                created_count += created
            results.append((model.__name__, len(rows), created_count))
        return results
