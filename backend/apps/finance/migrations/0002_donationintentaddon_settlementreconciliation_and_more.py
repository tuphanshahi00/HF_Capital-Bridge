import django.db.models.deletion
import django.utils.timezone
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('campaigns', '0002_campaign_beneficiary_consent_and_more'),
        ('finance', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='DonationIntentAddOn',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title_snapshot', models.CharField(max_length=180)),
                ('unit_amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('quantity', models.PositiveSmallIntegerField(default=1)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
            ],
            options={
                'db_table': 'finance_donation_add_on',
            },
        ),
        migrations.CreateModel(
            name='SettlementReconciliation',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('provider', models.CharField(choices=[('esewa', 'eSewa'), ('khalti', 'Khalti'), ('fonepay', 'Fonepay'), ('connectips', 'connectIPS')], max_length=16)),
                ('source_file_name', models.CharField(max_length=180)),
                ('source_sha256', models.CharField(max_length=64)),
                ('status', models.CharField(choices=[('needs_review', 'Needs review'), ('ready', 'Ready for independent review'), ('reconciled', 'Reconciled'), ('rejected', 'Rejected')], default='needs_review', max_length=16)),
                ('row_count', models.PositiveIntegerField(default=0)),
                ('matched_count', models.PositiveIntegerField(default=0)),
                ('exception_count', models.PositiveIntegerField(default=0)),
                ('provider_total', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=14)),
                ('review_note', models.CharField(blank=True, max_length=500)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
            ],
            options={
                'db_table': 'finance_settlement_reconciliation',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='SettlementReconciliationLine',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('row_number', models.PositiveIntegerField()),
                ('merchant_reference', models.CharField(max_length=80)),
                ('provider_reference', models.CharField(blank=True, max_length=180)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('currency', models.CharField(max_length=3)),
                ('provider_status', models.CharField(max_length=40)),
                ('match_status', models.CharField(choices=[('matched', 'Matched'), ('unknown_attempt', 'No matching payment attempt'), ('amount_mismatch', 'Amount mismatch'), ('currency_mismatch', 'Currency mismatch'), ('provider_reference_mismatch', 'Provider reference mismatch'), ('payment_not_confirmed', 'Payment not confirmed in Capital Bridge'), ('ledger_missing', 'Confirmed payment has no ledger posting'), ('duplicate_reference', 'Duplicate merchant reference in report'), ('unsupported_status', 'Unsupported provider status')], max_length=32)),
                ('payment_attempt_id', models.UUIDField(blank=True, null=True)),
                ('note', models.CharField(blank=True, max_length=240)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
            ],
            options={
                'db_table': 'finance_settlement_reconciliation_line',
                'ordering': ('row_number',),
            },
        ),
        migrations.AddField(
            model_name='donationintent',
            name='confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='donationintent',
            name='message_to_creator',
            field=models.CharField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name='donationintent',
            name='reward_tier',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='donation_intents', to='campaigns.campaignrewardtier'),
        ),
        migrations.AddField(
            model_name='ledgerentry',
            name='campaign',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='ledger_entries', to='campaigns.campaign'),
        ),
        migrations.AddField(
            model_name='payoutrequest',
            name='failure_reason',
            field=models.CharField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name='payoutrequest',
            name='processed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='payoutrequest',
            name='processed_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='payouts_processed', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='payoutrequest',
            name='review_note',
            field=models.CharField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name='payoutrequest',
            name='reviewed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='refundrecord',
            name='failure_reason',
            field=models.CharField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name='refundrecord',
            name='processed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='refundrecord',
            name='processed_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='refunds_processed', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='refundrecord',
            name='review_note',
            field=models.CharField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name='refundrecord',
            name='reviewed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='ledgeraccount',
            name='kind',
            field=models.CharField(choices=[('cash_clearing', 'Cash clearing'), ('campaign_payable', 'Campaign payable'), ('platform_revenue', 'Platform revenue'), ('refund_payable', 'Approved refunds payable'), ('payout_payable', 'Approved payouts payable')], max_length=24),
        ),
        migrations.AddConstraint(
            model_name='payoutrequest',
            constraint=models.UniqueConstraint(condition=models.Q(('external_reference', ''), _negated=True), fields=('external_reference',), name='fin_payout_ext_ref_uniq'),
        ),
        migrations.AddConstraint(
            model_name='refundrecord',
            constraint=models.UniqueConstraint(condition=models.Q(('external_reference', ''), _negated=True), fields=('external_reference',), name='fin_refund_ext_ref_uniq'),
        ),
        migrations.AddField(
            model_name='donationintentaddon',
            name='donation',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='selected_add_ons', to='finance.donationintent'),
        ),
        migrations.AddField(
            model_name='donationintentaddon',
            name='reward_add_on',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='donation_selections', to='campaigns.campaignrewardaddon'),
        ),
        migrations.AddField(
            model_name='settlementreconciliation',
            name='created_by',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='settlement_imports_created', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='settlementreconciliation',
            name='reviewed_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='settlement_imports_reviewed', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='settlementreconciliationline',
            name='reconciliation',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lines', to='finance.settlementreconciliation'),
        ),
        migrations.AddConstraint(
            model_name='donationintentaddon',
            constraint=models.UniqueConstraint(fields=('donation', 'reward_add_on'), name='uniq_donation_reward_addon'),
        ),
        migrations.AddConstraint(
            model_name='donationintentaddon',
            constraint=models.CheckConstraint(condition=models.Q(('unit_amount__gt', 0)), name='fin_addon_unit_positive'),
        ),
        migrations.AddConstraint(
            model_name='donationintentaddon',
            constraint=models.CheckConstraint(condition=models.Q(('quantity__gt', 0)), name='fin_addon_quantity_positive'),
        ),
        migrations.AddConstraint(
            model_name='settlementreconciliation',
            constraint=models.UniqueConstraint(fields=('provider', 'source_sha256'), name='uniq_settlement_report_hash'),
        ),
        migrations.AddConstraint(
            model_name='settlementreconciliation',
            constraint=models.CheckConstraint(condition=models.Q(('provider_total__gte', 0)), name='fin_settlement_total_nonnegative'),
        ),
        migrations.AddConstraint(
            model_name='settlementreconciliationline',
            constraint=models.UniqueConstraint(fields=('reconciliation', 'row_number'), name='uniq_settlement_row_number'),
        ),
        migrations.AddConstraint(
            model_name='settlementreconciliationline',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gte', 0)), name='fin_settlement_line_amount_nonnegative'),
        ),
    ]
