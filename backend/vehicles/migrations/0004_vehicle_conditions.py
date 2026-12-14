from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("vehicles", "0003_availabilitypolicy_availabilityschedule_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="vehiclelisting",
            name="condition",
            field=models.CharField(
                choices=[("excellent", "Excellent"), ("good", "Good"), ("fair", "Fair")],
                max_length=12,
            ),
        ),
        migrations.AlterField(
            model_name="suggestedrate",
            name="condition",
            field=models.CharField(
                choices=[("excellent", "Excellent"), ("good", "Good"), ("fair", "Fair")],
                max_length=12,
            ),
        ),
    ]
