import uuid

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0002_phase2_identity"),
    ]

    operations = [
        migrations.CreateModel(
            name="Organization",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=180)),
                ("slug", models.SlugField(max_length=200, unique=True)),
                ("organization_type", models.CharField(choices=[("nonprofit", "Non-profit / NGO"), ("company", "Company / business"), ("community_group", "Community group"), ("education", "Educational institution"), ("individual", "Individual project"), ("other", "Other")], max_length=32)),
                ("description", models.TextField(blank=True, max_length=5000)),
                ("website", models.URLField(blank=True, max_length=500)),
                ("verification_status", models.CharField(choices=[("draft", "Draft"), ("pending_review", "Pending review"), ("verified", "Verified"), ("changes_requested", "Changes requested"), ("rejected", "Rejected"), ("suspended", "Suspended")], default="draft", max_length=24)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organizations_created", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "organizations_organization", "ordering": ("name",)},
        ),
        migrations.AddIndex(
            model_name="organization",
            index=models.Index(fields=["verification_status", "created_at"], name="org_status_created_idx"),
        ),
        migrations.CreateModel(
            name="OrganizationMembership",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("role", models.CharField(choices=[("owner", "Owner"), ("admin", "Admin"), ("editor", "Editor"), ("member", "Member")], max_length=16)),
                ("status", models.CharField(choices=[("active", "Active"), ("suspended", "Suspended"), ("removed", "Removed")], default="active", max_length=16)),
                ("joined_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("invited_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="organization_memberships_invited", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to="organizations.organization")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organization_memberships", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "organizations_membership", "ordering": ("joined_at",)},
        ),
        migrations.AddConstraint(
            model_name="organizationmembership",
            constraint=models.UniqueConstraint(fields=("organization", "user"), name="uniq_org_membership_user"),
        ),
        migrations.AddIndex(
            model_name="organizationmembership",
            index=models.Index(fields=["organization", "status", "role"], name="org_member_access_idx"),
        ),
        migrations.CreateModel(
            name="OrganizationInvitation",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("email", models.EmailField(max_length=254)),
                ("role", models.CharField(choices=[("admin", "Admin"), ("editor", "Editor"), ("member", "Member")], max_length=16)),
                ("token_hash", models.CharField(max_length=64, unique=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("expires_at", models.DateTimeField()),
                ("accepted_at", models.DateTimeField(blank=True, null=True)),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("invited_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organization_invitations_sent", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="invitations", to="organizations.organization")),
            ],
            options={"db_table": "organizations_invitation", "ordering": ("-created_at",)},
        ),
        migrations.AddConstraint(
            model_name="organizationinvitation",
            constraint=models.UniqueConstraint(condition=models.Q(("accepted_at__isnull", True), ("revoked_at__isnull", True)), fields=("organization", "email"), name="uniq_open_org_invite_email"),
        ),
        migrations.AddIndex(
            model_name="organizationinvitation",
            index=models.Index(fields=["organization", "expires_at"], name="org_invite_expiry_idx"),
        ),
        migrations.CreateModel(
            name="OrganizationAuditEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("action", models.CharField(choices=[("created", "Organization created"), ("invited", "Member invited"), ("invitation_accepted", "Invitation accepted"), ("role_changed", "Member role changed"), ("member_removed", "Member removed"), ("ownership_transferred", "Ownership transferred"), ("profile_updated", "Organization profile updated")], max_length=32)),
                ("previous_role", models.CharField(blank=True, max_length=16)),
                ("new_role", models.CharField(blank=True, max_length=16)),
                ("reason", models.CharField(blank=True, max_length=500)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="organization_audit_actions", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="audit_events", to="organizations.organization")),
                ("subject_user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="organization_audit_subject_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "organizations_audit_event", "ordering": ("-created_at",)},
        ),
        migrations.AddIndex(
            model_name="organizationauditevent",
            index=models.Index(fields=["organization", "created_at"], name="org_audit_created_idx"),
        ),
    ]
