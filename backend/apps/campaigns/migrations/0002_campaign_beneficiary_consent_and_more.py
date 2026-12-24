import apps.campaigns.models
import django.db.models.deletion
import django.utils.timezone
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('campaigns', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='campaign',
            name='beneficiary_consent',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='campaign',
            name='beneficiary_consent_confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='campaignteammembership',
            name='role',
            field=models.CharField(choices=[('editor', 'Editor'), ('story_manager', 'Story manager'), ('analyst', 'Analyst'), ('updates_manager', 'Updates manager'), ('fulfilment_manager', 'Fulfilment manager'), ('viewer', 'Viewer')], max_length=24),
        ),
        migrations.CreateModel(
            name='CampaignEvidence',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('evidence_type', models.CharField(choices=[('beneficiary_authority', 'Beneficiary authority'), ('beneficiary_consent', 'Beneficiary consent'), ('budget_support', 'Budget supporting document'), ('other', 'Other supporting document')], max_length=32)),
                ('file', models.FileField(upload_to=apps.campaigns.models.campaign_evidence_upload_path)),
                ('original_filename', models.CharField(max_length=255)),
                ('mime_type', models.CharField(max_length=100)),
                ('file_size', models.PositiveBigIntegerField()),
                ('sha256', models.CharField(max_length=64)),
                ('client_upload_id', models.UUIDField(blank=True, null=True)),
                ('status', models.CharField(choices=[('pending', 'Pending review'), ('verified', 'Verified'), ('changes_requested', 'Changes requested'), ('rejected', 'Rejected')], default='pending', max_length=24)),
                ('review_note', models.TextField(blank=True, max_length=2000)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='evidence_documents', to='campaigns.campaign')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='campaign_evidence_reviews', to=settings.AUTH_USER_MODEL)),
                ('uploaded_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_evidence_uploads', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'campaigns_evidence',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignEvidenceReviewEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('decision', models.CharField(choices=[('pending', 'Pending review'), ('verified', 'Verified'), ('changes_requested', 'Changes requested'), ('rejected', 'Rejected')], max_length=24)),
                ('note', models.TextField(blank=True, max_length=2000)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('evidence', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='review_events', to='campaigns.campaignevidence')),
                ('reviewer', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_evidence_review_events', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'campaigns_evidence_review_event',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignFAQ',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('question', models.CharField(max_length=240)),
                ('answer', models.TextField(max_length=3000)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('is_public', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='faqs', to='campaigns.campaign')),
            ],
            options={
                'db_table': 'campaigns_faq',
                'ordering': ('sort_order', 'created_at'),
            },
        ),
        migrations.CreateModel(
            name='CampaignMedia',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('kind', models.CharField(choices=[('cover', 'Cover image'), ('gallery', 'Gallery image'), ('video', 'Campaign video')], max_length=12)),
                ('file', models.FileField(upload_to=apps.campaigns.models.campaign_media_upload_path)),
                ('original_filename', models.CharField(max_length=255)),
                ('mime_type', models.CharField(max_length=100)),
                ('file_size', models.PositiveBigIntegerField()),
                ('sha256', models.CharField(max_length=64)),
                ('alt_text', models.CharField(blank=True, max_length=300)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('is_public', models.BooleanField(default=False)),
                ('client_upload_id', models.UUIDField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='media_items', to='campaigns.campaign')),
                ('uploaded_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_media_uploads', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'campaigns_media',
                'ordering': ('sort_order', 'created_at'),
            },
        ),
        migrations.CreateModel(
            name='CampaignMilestone',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=180)),
                ('due_date', models.DateField(blank=True, null=True)),
                ('description', models.TextField(max_length=2000)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='milestones', to='campaigns.campaign')),
            ],
            options={
                'db_table': 'campaigns_milestone',
                'ordering': ('sort_order', 'created_at'),
            },
        ),
        migrations.CreateModel(
            name='CampaignRewardTier',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=180)),
                ('description', models.TextField(blank=True, max_length=2000)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('quantity_limit', models.PositiveIntegerField(blank=True, null=True)),
                ('estimated_delivery', models.CharField(blank=True, help_text='Expected delivery month in YYYY-MM format.', max_length=7)),
                ('requires_shipping', models.BooleanField(default=False)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reward_tiers', to='campaigns.campaign')),
            ],
            options={
                'db_table': 'campaigns_reward_tier',
                'ordering': ('sort_order', 'created_at'),
            },
        ),
        migrations.CreateModel(
            name='CampaignRewardAddOn',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=180)),
                ('description', models.CharField(blank=True, max_length=500)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('reward_tier', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='add_ons', to='campaigns.campaignrewardtier')),
            ],
            options={
                'db_table': 'campaigns_reward_add_on',
                'ordering': ('sort_order', 'created_at'),
            },
        ),
        migrations.CreateModel(
            name='CampaignBudgetItem',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('label', models.CharField(max_length=120)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('details', models.CharField(blank=True, max_length=500)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='budget_items', to='campaigns.campaign')),
            ],
            options={
                'db_table': 'campaigns_budget_item',
                'ordering': ('sort_order', 'created_at'),
                'constraints': [models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='camp_budget_amount_positive')],
            },
        ),
        migrations.AddConstraint(
            model_name='campaignevidence',
            constraint=models.UniqueConstraint(condition=models.Q(('client_upload_id__isnull', False)), fields=('campaign', 'client_upload_id'), name='uniq_campaign_evidence_upload'),
        ),
        migrations.AddIndex(
            model_name='campaignmedia',
            index=models.Index(fields=['campaign', 'kind', 'sort_order'], name='camp_media_order_idx'),
        ),
        migrations.AddConstraint(
            model_name='campaignmedia',
            constraint=models.UniqueConstraint(condition=models.Q(('client_upload_id__isnull', False)), fields=('campaign', 'client_upload_id'), name='uniq_campaign_client_upload'),
        ),
        migrations.AddConstraint(
            model_name='campaignrewardtier',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='camp_reward_amount_positive'),
        ),
        migrations.AddConstraint(
            model_name='campaignrewardaddon',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='camp_addon_amount_positive'),
        ),
    ]
