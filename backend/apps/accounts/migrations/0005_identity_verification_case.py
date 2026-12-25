import uuid

import django.utils.timezone
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0004_profile_and_avatar"),
    ]

    operations = [
        migrations.CreateModel(
            name="IdentityVerificationCase",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("applicant_type", models.CharField(choices=[("creator", "Creator"), ("investor", "Investor / backer")], max_length=16)),
                ("status", models.CharField(choices=[("draft", "Draft"), ("pending_review", "Pending review"), ("pending_finalization", "Pending independent finalization"), ("verified", "Verified"), ("changes_requested", "Changes requested"), ("rejected", "Rejected")], default="draft", max_length=24)),
                ("evidence_reference", models.CharField(blank=True, max_length=160)),
                ("policy_version", models.CharField(blank=True, max_length=32)),
                ("declaration_accepted_at", models.DateTimeField(blank=True, null=True)),
                ("submitted_at", models.DateTimeField(blank=True, null=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("review_reason", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="identity_cases_reviewed", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="identity_verification_cases", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "accounts_identity_verification_case", "ordering": ("-updated_at",)},
        ),
        migrations.AddConstraint(
            model_name="identityverificationcase",
            constraint=models.UniqueConstraint(fields=("user", "applicant_type"), name="uniq_identity_case_user_type"),
        ),
        migrations.AddIndex(
            model_name="identityverificationcase",
            index=models.Index(fields=["status", "submitted_at"], name="acct_identity_status_sub_idx"),
        ),
    ]
