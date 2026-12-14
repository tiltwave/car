from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("reservations", "0005_reservationsettings_email_enabled")]

    operations = [
        migrations.AddField(
            model_name="reservation",
            name="actual_pickup_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
