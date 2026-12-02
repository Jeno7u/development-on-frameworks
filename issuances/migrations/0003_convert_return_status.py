from django.db import migrations


def migrate_statuses(apps, schema_editor):
    issuance = apps.get_model("issuances", "Issuance")
    rows = issuance.objects.using(schema_editor.connection.alias)
    rows.filter(is_returned=True).update(status="completed")
    rows.filter(is_returned=False).update(status="active")


def restore_return_flag(apps, schema_editor):
    issuance = apps.get_model("issuances", "Issuance")
    rows = issuance.objects.using(schema_editor.connection.alias)
    rows.filter(status="completed").update(is_returned=True)
    rows.exclude(status="completed").update(is_returned=False)


class Migration(migrations.Migration):
    dependencies = [("issuances", "0002_localize_admin_fields")]

    operations = [
        migrations.RemoveConstraint(
            model_name="issuance", name="issuance_valid_return_date"
        ),
        migrations.RunPython(migrate_statuses, restore_return_flag),
    ]
