import uuid

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="email_verified_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name="EmailVerificationToken",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("token_hash", models.CharField(max_length=64, unique=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("expires_at", models.DateTimeField()),
                ("consumed_at", models.DateTimeField(blank=True, null=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="email_verification_tokens", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "accounts_email_verification_token"},
        ),
        migrations.AddIndex(
            model_name="emailverificationtoken",
            index=models.Index(fields=["user", "expires_at"], name="acct_email_token_user_exp"),
        ),
        migrations.CreateModel(
            name="StaffRoleAssignment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("role", models.CharField(choices=[("verification_reviewer", "Verification reviewer"), ("finance_reviewer", "Finance reviewer"), ("moderator", "Moderator"), ("support", "Support"), ("administrator", "Administrator")], max_length=32)),
                ("reason", models.CharField(max_length=500)),
                ("granted_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("granted_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="staff_roles_granted", to=settings.AUTH_USER_MODEL)),
                ("revoked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="staff_roles_revoked", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="staff_role_assignments", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "accounts_staff_role_assignment"},
        ),
        migrations.AddIndex(
            model_name="staffroleassignment",
            index=models.Index(fields=["user", "role", "revoked_at"], name="acct_staff_role_active_idx"),
        ),
        migrations.AddConstraint(
            model_name="staffroleassignment",
            constraint=models.UniqueConstraint(condition=models.Q(("revoked_at__isnull", True)), fields=("user", "role"), name="uniq_active_staff_role_per_user"),
        ),
    ]
