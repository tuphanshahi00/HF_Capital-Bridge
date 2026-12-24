
import django.db.models.deletion
import django.utils.timezone
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('campaigns', '0002_campaign_beneficiary_consent_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='CampaignComment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('body', models.TextField(max_length=3000)),
                ('status', models.CharField(choices=[('published', 'Published'), ('hidden', 'Hidden')], default='published', max_length=12)),
                ('edited_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('author', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_comments', to=settings.AUTH_USER_MODEL)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='comments', to='campaigns.campaign')),
                ('parent', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='replies', to='community.campaigncomment')),
            ],
            options={
                'db_table': 'community_campaign_comment',
                'ordering': ('created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignCommentReport',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('reason', models.CharField(max_length=80)),
                ('details', models.CharField(blank=True, max_length=1000)),
                ('status', models.CharField(choices=[('open', 'Open'), ('reviewed', 'Reviewed'), ('dismissed', 'Dismissed')], default='open', max_length=12)),
                ('review_note', models.CharField(blank=True, max_length=500)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('comment', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reports', to='community.campaigncomment')),
                ('reporter', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_comment_reports', to=settings.AUTH_USER_MODEL)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='campaign_comment_reports_reviewed', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'community_comment_report',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignFollow',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('notifications_enabled', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='follows', to='campaigns.campaign')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='campaign_follows', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'community_campaign_follow',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignPoll',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('question', models.CharField(max_length=240)),
                ('description', models.CharField(blank=True, max_length=1000)),
                ('status', models.CharField(choices=[('open', 'Open'), ('closed', 'Closed'), ('archived', 'Archived')], default='open', max_length=12)),
                ('closes_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='polls', to='campaigns.campaign')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_polls_created', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'community_campaign_poll',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='CampaignPollOption',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('label', models.CharField(max_length=160)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('poll', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='options', to='community.campaignpoll')),
            ],
            options={
                'db_table': 'community_campaign_poll_option',
                'ordering': ('sort_order', 'created_at'),
            },
        ),
        migrations.CreateModel(
            name='CampaignPollVote',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('option', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='votes', to='community.campaignpolloption')),
                ('poll', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='votes', to='community.campaignpoll')),
                ('voter', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='campaign_poll_votes', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'community_campaign_poll_vote',
            },
        ),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('kind', models.CharField(choices=[('campaign_update', 'Campaign update'), ('comment', 'Comment'), ('reply', 'Reply'), ('new_follower', 'New follower'), ('contribution', 'Contribution'), ('reward_order', 'Reward order'), ('fulfilment', 'Fulfilment update'), ('system', 'System')], max_length=24)),
                ('title', models.CharField(max_length=180)),
                ('message', models.CharField(max_length=500)),
                ('target_path', models.CharField(blank=True, max_length=500)),
                ('dedupe_key', models.CharField(max_length=180)),
                ('read_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('recipient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'community_notification',
                'ordering': ('-created_at',),
            },
        ),
        migrations.AddIndex(
            model_name='campaigncomment',
            index=models.Index(fields=['campaign', 'status', 'created_at'], name='comm_comment_campaign_idx'),
        ),
        migrations.AddIndex(
            model_name='campaigncomment',
            index=models.Index(fields=['parent', 'created_at'], name='comm_comment_parent_idx'),
        ),
        migrations.AddConstraint(
            model_name='campaigncommentreport',
            constraint=models.UniqueConstraint(fields=('comment', 'reporter'), name='uniq_comment_reporter'),
        ),
        migrations.AddIndex(
            model_name='campaignfollow',
            index=models.Index(fields=['user', 'created_at'], name='comm_follow_user_date_idx'),
        ),
        migrations.AddConstraint(
            model_name='campaignfollow',
            constraint=models.UniqueConstraint(fields=('campaign', 'user'), name='uniq_campaign_follow_user'),
        ),
        migrations.AddIndex(
            model_name='campaignpoll',
            index=models.Index(fields=['campaign', 'status', 'created_at'], name='comm_poll_campaign_idx'),
        ),
        migrations.AddConstraint(
            model_name='campaignpolloption',
            constraint=models.UniqueConstraint(fields=('poll', 'label'), name='uniq_poll_option_label'),
        ),
        migrations.AddIndex(
            model_name='campaignpollvote',
            index=models.Index(fields=['poll', 'option'], name='comm_poll_vote_count_idx'),
        ),
        migrations.AddConstraint(
            model_name='campaignpollvote',
            constraint=models.UniqueConstraint(fields=('poll', 'voter'), name='uniq_poll_vote_voter'),
        ),
        migrations.AddIndex(
            model_name='notification',
            index=models.Index(fields=['recipient', 'read_at', 'created_at'], name='comm_notification_inbox_idx'),
        ),
        migrations.AddConstraint(
            model_name='notification',
            constraint=models.UniqueConstraint(fields=('recipient', 'dedupe_key'), name='uniq_notification_recipient_dedupe'),
        ),
    ]
