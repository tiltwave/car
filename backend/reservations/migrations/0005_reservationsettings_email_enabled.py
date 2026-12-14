from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("reservations", "0004_alter_reservationsettings_email_admin_cancellation_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="reservationsettings",
            name="email_enabled",
            field=models.BooleanField(
                default=True,
                help_text=(
                    "Recommended: keep enabled. Turning this off stops all reservation emails for "
                    "everyone, including retries. It does not disable account "
                    "verification/sign-in emails."
                ),
                verbose_name="Send reservation emails globally",
            ),
        ),
    ]
