import uuid

import django.db.models.deletion
import django.utils.timezone
import apps.organizations.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="organizationauditevent",
            name="action",
            field=models.CharField(choices=[("created", "Organization created"), ("invited", "Member invited"), ("invitation_accepted", "Invitation accepted"), ("role_changed", "Member role changed"), ("member_removed", "Member removed"), ("ownership_transferred", "Ownership transferred"), ("profile_updated", "Organization profile updated"), ("verification_submitted", "Verification evidence submitted")], max_length=32),
        ),
        migrations.CreateModel(
            name="OrganizationEvidence",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("evidence_type", models.CharField(choices=[("identity_document", "Owner identity document"), ("registration_document", "Organization registration document"), ("authority_document", "Authority to represent organization"), ("address_document", "Organization address document"), ("other", "Other supporting document")], max_length=32)),
                ("file", models.FileField(upload_to=apps.organizations.models.organization_evidence_upload_path)),
                ("original_filename", models.CharField(max_length=255)),
                ("mime_type", models.CharField(max_length=100)),
                ("file_size", models.PositiveBigIntegerField()),
                ("sha256", models.CharField(max_length=64)),
                ("status", models.CharField(choices=[("draft", "Draft upload"), ("pending", "Pending review"), ("verified", "Verified"), ("changes_requested", "Changes requested"), ("rejected", "Rejected")], default="draft", max_length=24)),
                ("review_note", models.TextField(blank=True, max_length=2000)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="evidence_documents", to="organizations.organization")),
                ("uploaded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organization_evidence_uploads", to=settings.AUTH_USER_MODEL)),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="organization_evidence_reviews", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "organizations_evidence", "ordering": ("-created_at",)},
        ),
        migrations.AddIndex(
            model_name="organizationevidence",
            index=models.Index(fields=["organization", "evidence_type", "status"], name="org_evidence_status_idx"),
        ),
        migrations.CreateModel(
            name="OrganizationEvidenceReviewEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("decision", models.CharField(choices=[("verified", "Verified"), ("changes_requested", "Changes requested"), ("rejected", "Rejected")], max_length=24)),
                ("note", models.TextField(blank=True, max_length=2000)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("evidence", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="review_events", to="organizations.organizationevidence")),
                ("reviewer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organization_evidence_review_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "organizations_evidence_review_event", "ordering": ("-created_at",)},
        ),
    ]
