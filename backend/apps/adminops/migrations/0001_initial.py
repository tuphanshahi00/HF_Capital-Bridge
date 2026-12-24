
import django.db.models.deletion
import django.utils.timezone
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AdminAuditEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('action', models.CharField(max_length=100)),
                ('target_type', models.CharField(blank=True, max_length=80)),
                ('target_id', models.CharField(blank=True, max_length=80)),
                ('reason', models.CharField(blank=True, max_length=500)),
                ('outcome', models.CharField(choices=[('success', 'Success'), ('denied', 'Denied'), ('failed', 'Failed')], default='success', max_length=12)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('actor', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='admin_audit_events', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'adminops_audit_event',
                'ordering': ('-created_at',),
                'indexes': [models.Index(fields=['created_at', 'action'], name='adm_audit_created_action_idx'), models.Index(fields=['actor', 'created_at'], name='adm_audit_actor_date_idx')],
            },
        ),
        migrations.CreateModel(
            name='FeedbackEntry',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('topic', models.CharField(default='general', max_length=80)),
                ('rating', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('message', models.TextField(max_length=3000)),
                ('status', models.CharField(choices=[('new', 'New'), ('reviewing', 'Reviewing'), ('acknowledged', 'Acknowledged'), ('closed', 'Closed')], default='new', max_length=16)),
                ('staff_response', models.CharField(blank=True, max_length=1000)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='feedback_reviewed', to=settings.AUTH_USER_MODEL)),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='capital_bridge_feedback', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'adminops_feedback_entry',
                'ordering': ('-created_at',),
                'indexes': [models.Index(fields=['status', 'created_at'], name='adm_feedback_queue_idx')],
            },
        ),
        migrations.CreateModel(
            name='PenetrationTestAssessment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('assessor', models.CharField(max_length=180)),
                ('scope', models.CharField(max_length=1000)),
                ('report_reference', models.CharField(max_length=240)),
                ('test_completed_at', models.DateTimeField()),
                ('open_findings', models.PositiveIntegerField(default=0)),
                ('status', models.CharField(choices=[('pending_review', 'Pending independent review'), ('passed', 'Passed'), ('failed', 'Failed')], default='pending_review', max_length=16)),
                ('review_note', models.CharField(blank=True, max_length=1000)),
                ('submitted_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='penetration_tests_reviewed', to=settings.AUTH_USER_MODEL)),
                ('submitted_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='penetration_tests_submitted', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'adminops_penetration_test_assessment',
                'ordering': ('-test_completed_at',),
                'indexes': [models.Index(fields=['status', 'test_completed_at'], name='adm_pentest_status_idx')],
            },
        ),
        migrations.CreateModel(
            name='SecurityControlEvidence',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('document_key', models.CharField(choices=[('securityRules', 'Security rules'), ('loginRules', 'Login rules'), ('dataRules', 'Data rules'), ('threatMap', 'Threat map'), ('launchChecklist', 'Launch checklist')], max_length=32)),
                ('check_key', models.CharField(max_length=80)),
                ('evidence_reference', models.CharField(max_length=240)),
                ('note', models.CharField(blank=True, max_length=1000)),
                ('status', models.CharField(choices=[('pending_review', 'Pending review'), ('verified', 'Verified'), ('rejected', 'Rejected')], default='pending_review', max_length=16)),
                ('review_note', models.CharField(blank=True, max_length=1000)),
                ('valid_until', models.DateTimeField(blank=True, null=True)),
                ('submitted_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='security_evidence_reviewed', to=settings.AUTH_USER_MODEL)),
                ('submitted_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='security_evidence_submitted', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'adminops_security_control_evidence',
                'ordering': ('-submitted_at',),
                'indexes': [models.Index(fields=['document_key', 'check_key', 'status'], name='adm_security_evidence_idx')],
            },
        ),
        migrations.CreateModel(
            name='StaffRoleChangeRequest',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('role', models.CharField(choices=[('verification_reviewer', 'Verification reviewer'), ('finance_reviewer', 'Finance reviewer'), ('moderator', 'Moderator'), ('support', 'Support'), ('security_admin', 'Security administrator'), ('administrator', 'Administrator')], max_length=32)),
                ('action', models.CharField(choices=[('grant', 'Grant role'), ('revoke', 'Revoke role')], max_length=8)),
                ('reason', models.CharField(max_length=500)),
                ('review_note', models.CharField(blank=True, max_length=500)),
                ('status', models.CharField(choices=[('pending', 'Pending second-person approval'), ('approved', 'Approved'), ('rejected', 'Rejected')], default='pending', max_length=12)),
                ('requested_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('requested_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='staff_role_changes_requested', to=settings.AUTH_USER_MODEL)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='staff_role_changes_reviewed', to=settings.AUTH_USER_MODEL)),
                ('target_user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='staff_role_change_requests', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'adminops_staff_role_change_request',
                'ordering': ('-requested_at',),
                'indexes': [models.Index(fields=['status', 'requested_at'], name='adm_role_req_status_idx')],
            },
        ),
        migrations.CreateModel(
            name='SupportTicket',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('subject', models.CharField(max_length=180)),
                ('category', models.CharField(default='general', max_length=40)),
                ('message', models.TextField(max_length=5000)),
                ('priority', models.CharField(choices=[('low', 'Low'), ('normal', 'Normal'), ('high', 'High'), ('urgent', 'Urgent')], default='normal', max_length=12)),
                ('status', models.CharField(choices=[('open', 'Open'), ('in_progress', 'In progress'), ('waiting', 'Waiting for user'), ('resolved', 'Resolved'), ('closed', 'Closed')], default='open', max_length=16)),
                ('resolution_note', models.CharField(blank=True, max_length=1000)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('resolved_at', models.DateTimeField(blank=True, null=True)),
                ('assigned_to', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='support_tickets_assigned', to=settings.AUTH_USER_MODEL)),
                ('requester', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='support_tickets', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'adminops_support_ticket',
                'ordering': ('-created_at',),
                'indexes': [models.Index(fields=['status', 'priority', 'created_at'], name='adm_support_queue_idx')],
            },
        ),
    ]
