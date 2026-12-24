
import django.db.models.deletion
import django.utils.timezone
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('campaigns', '0002_campaign_beneficiary_consent_and_more'),
        ('finance', '0002_donationintentaddon_settlementreconciliation_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='RewardOrder',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('order_reference', models.CharField(max_length=40, unique=True)),
                ('reward_title_snapshot', models.CharField(max_length=180)),
                ('quantity', models.PositiveSmallIntegerField(default=1)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('status', models.CharField(choices=[('awaiting_survey', 'Awaiting survey'), ('address_required', 'Address required'), ('processing', 'Processing'), ('ready_to_ship', 'Ready to ship'), ('shipped', 'Shipped'), ('delivered', 'Delivered'), ('issue', 'Issue'), ('cancelled', 'Cancelled')], max_length=24)),
                ('shipping_required', models.BooleanField(default=False)),
                ('shipping_ciphertext', models.BinaryField(blank=True, null=True)),
                ('shipping_submitted_at', models.DateTimeField(blank=True, null=True)),
                ('survey_ciphertext', models.BinaryField(blank=True, null=True)),
                ('survey_questions_snapshot', models.JSONField(blank=True, default=None, null=True)),
                ('survey_submitted_at', models.DateTimeField(blank=True, null=True)),
                ('carrier', models.CharField(blank=True, max_length=100)),
                ('tracking_number', models.CharField(blank=True, max_length=180)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reward_orders', to='campaigns.campaign')),
                ('donation', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='reward_order', to='finance.donationintent')),
                ('reward_tier', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='orders', to='campaigns.campaignrewardtier')),
                ('supporter', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reward_orders', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'fulfilment_reward_order',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='RewardFulfilmentEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('from_status', models.CharField(blank=True, max_length=24)),
                ('to_status', models.CharField(max_length=24)),
                ('note', models.CharField(blank=True, max_length=500)),
                ('carrier_snapshot', models.CharField(blank=True, max_length=100)),
                ('tracking_snapshot', models.CharField(blank=True, max_length=180)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('actor', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reward_fulfilment_events', to=settings.AUTH_USER_MODEL)),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='events', to='fulfilment.rewardorder')),
            ],
            options={
                'db_table': 'fulfilment_reward_event',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='RewardOrderAddOn',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title_snapshot', models.CharField(max_length=180)),
                ('unit_amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('quantity', models.PositiveSmallIntegerField(default=1)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='add_ons', to='fulfilment.rewardorder')),
            ],
            options={
                'db_table': 'fulfilment_reward_order_addon',
            },
        ),
        migrations.CreateModel(
            name='RewardSurveyQuestion',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('label', models.CharField(max_length=240)),
                ('field_type', models.CharField(choices=[('text', 'Text'), ('textarea', 'Long text'), ('email', 'Email'), ('number', 'Number'), ('choice', 'Choice')], default='text', max_length=16)),
                ('options', models.JSONField(blank=True, default=list)),
                ('required', models.BooleanField(default=False)),
                ('is_active', models.BooleanField(default=True)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reward_survey_questions', to='campaigns.campaign')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reward_survey_questions_created', to=settings.AUTH_USER_MODEL)),
                ('reward_tier', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='survey_questions', to='campaigns.campaignrewardtier')),
            ],
            options={
                'db_table': 'fulfilment_reward_survey_question',
                'ordering': ('sort_order', 'created_at'),
            },
        ),
        migrations.AddIndex(
            model_name='rewardorder',
            index=models.Index(fields=['supporter', 'created_at'], name='ful_order_supporter_idx'),
        ),
        migrations.AddIndex(
            model_name='rewardorder',
            index=models.Index(fields=['campaign', 'status'], name='ful_order_campaign_idx'),
        ),
        migrations.AddConstraint(
            model_name='rewardorder',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='ful_order_amount_positive'),
        ),
        migrations.AddConstraint(
            model_name='rewardorder',
            constraint=models.CheckConstraint(condition=models.Q(('currency', 'NPR')), name='ful_order_npr_only'),
        ),
        migrations.AddConstraint(
            model_name='rewardorder',
            constraint=models.CheckConstraint(condition=models.Q(('quantity__gt', 0)), name='ful_order_quantity_positive'),
        ),
        migrations.AddConstraint(
            model_name='rewardorderaddon',
            constraint=models.CheckConstraint(condition=models.Q(('unit_amount__gt', 0)), name='ful_order_addon_amount_positive'),
        ),
        migrations.AddConstraint(
            model_name='rewardorderaddon',
            constraint=models.CheckConstraint(condition=models.Q(('quantity__gt', 0)), name='ful_order_addon_quantity_positive'),
        ),
        migrations.AddConstraint(
            model_name='rewardsurveyquestion',
            constraint=models.CheckConstraint(condition=models.Q(('field_type__in', ['text', 'textarea', 'email', 'number', 'choice'])), name='ful_survey_field_type_valid'),
        ),
    ]
