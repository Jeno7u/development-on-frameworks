"""Сотрудники и журнал выдачи оборудования."""
from django.conf import settings
from django.db import models


class Employee(models.Model):
    """Сотрудник, получающий оборудование."""

    name = models.CharField("ФИО", max_length=200)
    email = models.EmailField("Электронная почта")

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"

    def __str__(self):
        return self.name


class IssuanceQuerySet(models.QuerySet):
    """Выборки журнала по состоянию и дате."""

    def active(self):
        return self.filter(status=Issuance.Status.ACTIVE)

    def cancelled(self):
        return self.filter(status=Issuance.Status.CANCELLED)

    def completed(self):
        return self.filter(status=Issuance.Status.COMPLETED)

    def for_date(self, date):
        return self.filter(issue_date=date)

    def occupying_on(self, date):
        """Выдачи, которые занимали позицию на выбранную дату."""
        return self.filter(issue_date__lte=date).filter(
            models.Q(status=Issuance.Status.ACTIVE)
            | models.Q(status=Issuance.Status.COMPLETED, return_date__gt=date)
        )


class Issuance(models.Model):
    """Выдача конкретной единицы оборудования сотруднику."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Активно"
        CANCELLED = "cancelled", "Отменено"
        COMPLETED = "completed", "Возвращено"

    equipment = models.ForeignKey(
        "equipment.Equipment",
        verbose_name="Оборудование",
        on_delete=models.PROTECT,
        related_name="issuances",
        db_index=False,
    )
    employee = models.ForeignKey(
        Employee, verbose_name="Сотрудник",
        on_delete=models.PROTECT, related_name="issuances",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Владелец",
        related_name="owned_issuances",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    issue_date = models.DateField("Дата выдачи")
    status = models.CharField(
        "Статус выдачи", max_length=12, choices=Status.choices,
        default=Status.ACTIVE,
    )
    return_date = models.DateField(
        "Дата возврата", null=True, blank=True,
        help_text="Дата возврата может быть неизвестна.",
    )
    note = models.TextField("Комментарий", blank=True, max_length=500)

    objects = IssuanceQuerySet.as_manager()

    class Meta:
        verbose_name = "Выдача"
        verbose_name_plural = "Выдачи"
        permissions = [
            ("cancel_issuance", "Может отменять любые выдачи"),
        ]
        indexes = [
            models.Index(
                fields=["equipment", "issue_date"],
                name="issuance_item_date_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    status__in=("active", "cancelled", "completed")
                ),
                name="issuance_known_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(return_date__isnull=True)
                    | models.Q(
                        status="completed",
                        return_date__gte=models.F("issue_date"),
                    )
                ),
                name="issuance_completed_return_date",
            ),
        ]

    def __str__(self):
        return f"Выдача №{self.pk}"

    def cancel(self):
        """Отменить выдачу, если её статус ещё активен."""
        changed = type(self).objects.active().filter(pk=self.pk).update(
            status=self.Status.CANCELLED
        )
        if changed:
            self.status = self.Status.CANCELLED
        return bool(changed)
