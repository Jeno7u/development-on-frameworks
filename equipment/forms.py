"""GET-фильтры каталога оборудования."""
from django import forms


class InventorySearchForm(forms.Form):
    inventory_number = forms.IntegerField(
        label="Инвентарный номер",
        required=False,
        min_value=1,
        max_value=2**63 - 1,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    q = forms.CharField(
        label="Название",
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )


class AvailabilitySearchForm(forms.Form):
    date = forms.DateField(
        label="Дата",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(
            attrs={"type": "date", "class": "form-control"}
        ),
    )
