from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_phase2_identity"),
    ]

    operations = [
        migrations.AlterField(
            model_name="staffroleassignment",
            name="role",
            field=models.CharField(
                choices=[
                    ("verification_reviewer", "Verification reviewer"),
                    ("finance_reviewer", "Finance reviewer"),
                    ("moderator", "Moderator"),
                    ("support", "Support"),
                    ("security_admin", "Security administrator"),
                    ("administrator", "Administrator"),
                ],
                max_length=32,
            ),
        ),
    ]
