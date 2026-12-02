"""GET-фильтры журнала и статистики выдач."""
from django import forms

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
