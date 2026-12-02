"""Сотрудники и журнал выдачи оборудования."""
from django.db import models


class Employee(models.Model):
    """Сотрудник, получающий оборудование."""

    name = models.CharField(max_length=200)
    email = models.EmailField()

    def __str__(self):
        return self.name


class Issuance(models.Model):
    """Выдача конкретной единицы оборудования сотруднику."""

    equipment = models.ForeignKey(
        "equipment.Equipment",
        on_delete=models.PROTECT,
        related_name="issuances",
        db_index=False,
    )
    employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="issuances"
    )
    issue_date = models.DateField()
    is_returned = models.BooleanField(default=False)
    return_date = models.DateField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["equipment", "issue_date"],
                name="issuance_item_date_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(return_date__isnull=True)
                    | models.Q(
                        is_returned=True,
                        return_date__gte=models.F("issue_date"),
                    )
                ),
                name="issuance_valid_return_date",
            ),
        ]

    def __str__(self):
        return f"Выдача №{self.pk}"
