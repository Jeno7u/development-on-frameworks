"""Модель оборудования."""
from uuid import uuid4

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode


class Equipment(models.Model):
    """Инвентарная позиция и её состояние."""

    name = models.CharField("Название", max_length=200)
    inventory_number = models.PositiveBigIntegerField(
        "Инвентарный номер",
        db_index=True,
        validators=[MinValueValidator(1)],
        help_text="Целое положительное число из инвентарной ведомости.",
    )
    status = models.CharField(
        "Техническое состояние", max_length=100,
        help_text="Используйте «Ремонт» для техники, отправленной на ремонт.",
    )
    is_available = models.BooleanField(
        "Доступно по учёту", default=True,
        help_text="Признак в каталоге. Поиск на дату использует журнал выдач.",
    )
    slug = models.SlugField(
        "Адрес карточки", max_length=100, unique=True, editable=False
    )
    image = models.ImageField(
        "Фотография", upload_to="equipment/", blank=True
    )
    is_under_repair = models.GeneratedField(
        verbose_name="На ремонте",
        expression=models.Case(
            models.When(status="Ремонт", then=models.Value(True)),
            default=models.Value(False),
        ),
        output_field=models.BooleanField(),
        db_persist=True,
    )

    class Meta:
        verbose_name = "Единица оборудования"
        verbose_name_plural = "Оборудование"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(inventory_number__gt=0),
                name="equipment_inventory_positive",
            ),
        ]

    def __str__(self):
        return f"{self.name} (инв. № {self.inventory_number})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(unidecode(self.name))[:70].strip("-") or "equipment"
            suffix = self.pk if self.pk is not None else uuid4().hex[:12]
            self.slug = f"{base}-{suffix}"
        return super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("equipment:by-slug", kwargs={"slug": self.slug})
