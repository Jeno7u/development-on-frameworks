"""Модель оборудования."""
from django.core.validators import MinValueValidator
from django.db import models


class Equipment(models.Model):
    """Инвентарная позиция и её состояние."""

    name = models.CharField(max_length=200)
    inventory_number = models.PositiveBigIntegerField(
        db_index=True, validators=[MinValueValidator(1)]
    )
    status = models.CharField(max_length=100)
    is_available = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(inventory_number__gt=0),
                name="equipment_inventory_positive",
            ),
        ]

    def __str__(self):
        return f"{self.name} (инв. № {self.inventory_number})"
