"""Поиск оборудования и загрузка фотографий."""
from django import forms
from django.core.files.uploadedfile import UploadedFile

from .models import Equipment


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


class EquipmentPhotoForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ("image",)
        widgets = {
            "image": forms.FileInput(
                attrs={
                    "class": "form-control", "accept": "image/png,image/jpeg",
                }
            ),
        }
        help_texts = {"image": "PNG или JPEG, до 5 МБ."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["image"].required = True

    def clean_image(self):
        image = self.cleaned_data["image"]
        if not isinstance(image, UploadedFile):
            raise forms.ValidationError("Выберите новый файл.")
        if image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Размер фото должен быть до 5 МБ.")
        if image.image.format not in {"PNG", "JPEG"}:
            raise forms.ValidationError("Загрузите изображение PNG или JPEG.")
        return image
