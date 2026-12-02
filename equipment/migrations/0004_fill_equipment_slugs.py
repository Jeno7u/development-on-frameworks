from django.db import migrations, models
from django.utils.text import slugify
from unidecode import unidecode


def fill_slugs(apps, schema_editor):
    equipment = apps.get_model("equipment", "Equipment")
    items = equipment.objects.using(schema_editor.connection.alias)
    for item in items.filter(slug__isnull=True).iterator():
        base = slugify(unidecode(item.name))[:70].strip("-") or "equipment"
        items.filter(pk=item.pk).update(slug=f"{base}-{item.pk}")


class Migration(migrations.Migration):
    dependencies = [("equipment", "0003_localize_admin_fields")]

    operations = [
        migrations.RunPython(fill_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="equipment",
            name="slug",
            field=models.SlugField(
                "Адрес карточки", max_length=100, unique=True, editable=False
            ),
        ),
    ]
