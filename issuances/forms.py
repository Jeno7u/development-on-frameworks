"""GET-фильтр статистики выдач."""
from django import forms


class IssuanceStatisticsForm(forms.Form):
    minimum = forms.IntegerField(
        label="Минимум выдач на сотрудника",
        min_value=0,
        max_value=2**63 - 1,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
