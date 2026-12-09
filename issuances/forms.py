"""Фильтрация журнала, оформление и редактирование выдачи."""
from django import forms
from django.db.models import Q
from django.utils import timezone

from equipment.models import Equipment

from .models import Employee, Issuance

ISSUANCE_SORTS = {
    "newest": ("-issue_date", "-pk"),
    "oldest": ("issue_date", "pk"),
    "equipment": ("equipment__name", "-issue_date", "-pk"),
    "employee": ("employee__name", "-issue_date", "-pk"),
}


class IssuanceFilterForm(forms.Form):
    status = forms.ChoiceField(
        choices=Issuance.Status.choices,
        required=False,
        widget=forms.HiddenInput,
    )
    date = forms.DateField(
        label="Дата выдачи",
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(
            attrs={"type": "date", "class": "form-control"}
        ),
    )
    equipment = forms.TypedChoiceField(
        label="Оборудование",
        required=False,
        coerce=int,
        empty_value=None,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    employee = forms.TypedChoiceField(
        label="Сотрудник",
        required=False,
        coerce=int,
        empty_value=None,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    q = forms.CharField(
        label="Название, ФИО или email",
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    sort = forms.ChoiceField(
        label="Сортировка",
        choices=[
            ("newest", "Сначала новые"),
            ("oldest", "Сначала старые"),
            ("equipment", "По оборудованию"),
            ("employee", "По сотруднику"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        equipment = Equipment.objects.order_by(
            "inventory_number", "pk"
        ).values_list("pk", "name", "inventory_number")
        people = Employee.objects.order_by("name", "pk").values_list(
            "pk", "name"
        )
        self.fields["equipment"].choices = [
            ("", "Всё оборудование"),
            *((pk, f"{name} · № {number}") for pk, name, number in equipment),
        ]
        self.fields["employee"].choices = [("", "Все сотрудники"), *people]


class IssuanceStatisticsForm(forms.Form):
    minimum = forms.IntegerField(
        label="Минимум выдач на сотрудника",
        min_value=0,
        max_value=2**63 - 1,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )


class IssuanceForm(forms.ModelForm):
    class Meta:
        model = Issuance
        fields = ("equipment", "employee", "issue_date", "note")
        widgets = {
            "equipment": forms.Select(attrs={"class": "form-select"}),
            "employee": forms.Select(attrs={"class": "form-select"}),
            "issue_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date", "class": "form-control"},
            ),
            "note": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }
        labels = {"employee": "Получатель (сотрудник)"}
        help_texts = {
            "equipment": "Оборудование можно оформить после возврата "
                         "или отмены предыдущей выдачи.",
            "issue_date": "При создании укажите сегодняшнюю или будущую дату.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["equipment"].queryset = Equipment.objects.order_by(
            "inventory_number", "pk"
        )
        self.fields["employee"].queryset = Employee.objects.order_by(
            "name", "pk"
        )

    def clean_issue_date(self):
        issue_date = self.cleaned_data["issue_date"]
        if (
            issue_date < timezone.localdate()
            and issue_date != self.instance.issue_date
        ):
            raise forms.ValidationError(
                "Нельзя оформить выдачу на прошедшую дату."
            )
        return issue_date

    def clean(self):
        cleaned_data = super().clean()
        equipment = cleaned_data.get("equipment")
        issue_date = cleaned_data.get("issue_date")
        if equipment and issue_date:
            conflicts = Issuance.objects.filter(equipment=equipment).exclude(
                pk=self.instance.pk
            ).filter(
                Q(status=Issuance.Status.ACTIVE) | Q(
                    status=Issuance.Status.COMPLETED,
                    return_date__gt=issue_date,
                )
            )
            if conflicts.exists():
                raise forms.ValidationError(
                    "Оборудование занято на выбранную дату."
                )
        return cleaned_data
