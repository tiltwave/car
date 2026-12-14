from django.db import migrations


def seed(apps, schema_editor):
    apps.get_model("reservations", "ReservationSettings").objects.get_or_create(pk=1)
    reason = apps.get_model("reservations", "CancellationReason")
    for text, renter, owner in [
        ("Plans changed", True, True),
        ("Flight canceled or delayed", True, False),
        ("Car no longer needed", True, False),
        ("Car needs maintenance", False, True),
        ("Car unavailable", False, True),
        ("Personal emergency", True, True),
        ("Car not picked up by renter", False, False),
        ("Other", True, True),
    ]:
        reason.objects.create(text=text, renter=renter, owner=owner, admin=True)


class Migration(migrations.Migration):
    dependencies = [("reservations", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
