import django.db.models.deletion
import django.utils.timezone
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('organizations', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Campaign',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=180)),
                ('slug', models.SlugField(max_length=210, unique=True)),
                ('short_description', models.CharField(max_length=300)),
                ('story', models.TextField(max_length=30000)),
                ('campaign_model', models.CharField(choices=[('donation', 'Donation'), ('reward', 'Reward'), ('lending', 'Lending (disabled pending legal review)'), ('equity', 'Equity / investment (disabled pending legal review)')], default='donation', max_length=16)),
                ('category', models.CharField(max_length=60)),
                ('country', models.CharField(default='NP', max_length=2)),
                ('location', models.CharField(blank=True, max_length=180)),
                ('beneficiary_name', models.CharField(max_length=180)),
                ('beneficiary_relationship', models.CharField(blank=True, max_length=120)),
                ('goal_amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('deadline', models.DateField(blank=True, null=True)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('submitted', 'Submitted'), ('under_review', 'Under review'), ('changes_requested', 'Changes requested'), ('rejected', 'Rejected'), ('approved', 'Approved'), ('published', 'Published'), ('active', 'Active'), ('paused', 'Paused'), ('completed', 'Completed'), ('expired', 'Expired'), ('cancelled', 'Cancelled')], default='draft', max_length=24)),
                ('identity_verification_status', models.CharField(choices=[('not_started', 'Not started'), ('pending', 'Pending review'), ('verified', 'Verified'), ('changes_requested', 'Changes requested'), ('rejected', 'Rejected')], default='not_started', max_length=24)),
                ('beneficiary_verification_status', models.CharField(choices=[('not_started', 'Not started'), ('pending', 'Pending review'), ('verified', 'Verified'), ('changes_requested', 'Changes requested'), ('rejected', 'Rejected')], default='not_started', max_length=24)),
                ('campaign_verification_status', models.CharField(choices=[('not_started', 'Not started'), ('pending', 'Pending review'), ('verified', 'Verified'), ('changes_requested', 'Changes requested'), ('rejected', 'Rejected')], default='not_started', max_length=24)),
                ('payment_eligibility', models.CharField(choices=[('disabled', 'Disabled'), ('pending', 'Pending provider/legal checks'), ('enabled', 'Enabled')], default='disabled', max_length=16)),
                ('featured', models.BooleanField(default=False)),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('review_note', models.TextField(blank=True, max_length=3000)),
                ('published_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('creator', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaigns_created', to=settings.AUTH_USER_MODEL)),
                ('organization', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='campaigns', to='organizations.organization')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='campaigns_reviewed', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'campaigns_campaign',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignReviewEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('decision', models.CharField(choices=[('assigned', 'Assigned'), ('started', 'Review started'), ('changes_requested', 'Changes requested'), ('rejected', 'Rejected'), ('approved', 'Approved')], max_length=24)),
                ('note', models.TextField(blank=True, max_length=3000)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='review_events', to='campaigns.campaign')),
                ('reviewer', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_review_events', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'campaigns_review_event',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignTeamMembership',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('role', models.CharField(choices=[('editor', 'Editor'), ('story_manager', 'Story manager'), ('analyst', 'Analyst')], max_length=24)),
                ('active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='team_memberships', to='campaigns.campaign')),
                ('invited_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_team_invitations', to=settings.AUTH_USER_MODEL)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_team_memberships', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'campaigns_team_membership',
            },
        ),
        migrations.CreateModel(
            name='CampaignUpdate',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=180)),
                ('body', models.TextField(max_length=12000)),
                ('is_public', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('author', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_updates', to=settings.AUTH_USER_MODEL)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='updates', to='campaigns.campaign')),
            ],
            options={
                'db_table': 'campaigns_update',
                'ordering': ('-created_at',),
            },
        ),
        migrations.AddIndex(
            model_name='campaign',
            index=models.Index(fields=['status', 'created_at'], name='camp_status_created_idx'),
        ),
        migrations.AddIndex(
            model_name='campaign',
            index=models.Index(fields=['category', 'status'], name='camp_category_status_idx'),
        ),
        migrations.AddIndex(
            model_name='campaign',
            index=models.Index(fields=['country', 'status'], name='camp_country_status_idx'),
        ),
        migrations.AddIndex(
            model_name='campaignteammembership',
            index=models.Index(fields=['campaign', 'active'], name='camp_team_active_idx'),
        ),
        migrations.AddConstraint(
            model_name='campaignteammembership',
            constraint=models.UniqueConstraint(fields=('campaign', 'user'), name='uniq_campaign_team_user'),
        ),
    ]
