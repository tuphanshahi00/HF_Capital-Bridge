import django.db.models.deletion
import django.utils.timezone
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('campaigns', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='DonationIntent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('status', models.CharField(choices=[('created', 'Created'), ('pending', 'Pending provider confirmation'), ('succeeded', 'Succeeded'), ('failed', 'Failed'), ('cancelled', 'Cancelled'), ('refunded', 'Refunded')], default='created', max_length=16)),
                ('idempotency_key', models.CharField(max_length=128, unique=True)),
                ('provider', models.CharField(blank=True, max_length=40)),
                ('provider_reference', models.CharField(blank=True, max_length=180)),
                ('donor_display_name', models.CharField(blank=True, max_length=120)),
                ('is_anonymous', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='donation_intents', to='campaigns.campaign')),
                ('supporter', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='donation_intents', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'finance_donation_intent',
            },
        ),
        migrations.CreateModel(
            name='LedgerAccount',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('code', models.CharField(max_length=48, unique=True)),
                ('name', models.CharField(max_length=120)),
                ('kind', models.CharField(choices=[('cash_clearing', 'Cash clearing'), ('campaign_payable', 'Campaign payable'), ('platform_revenue', 'Platform revenue'), ('refund_payable', 'Refund payable')], max_length=24)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
            ],
            options={
                'db_table': 'finance_ledger_account',
                'constraints': [models.CheckConstraint(condition=models.Q(('currency', 'NPR')), name='fin_account_npr_only')],
            },
        ),
        migrations.CreateModel(
            name='LedgerTransaction',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('idempotency_key', models.CharField(max_length=128, unique=True)),
                ('reference_type', models.CharField(max_length=40)),
                ('reference_id', models.CharField(max_length=80)),
                ('description', models.CharField(max_length=240)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('status', models.CharField(choices=[('posted', 'Posted'), ('reversed', 'Reversed')], default='posted', max_length=12)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('reversal_of', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='reversal', to='finance.ledgertransaction')),
            ],
            options={
                'db_table': 'finance_ledger_transaction',
                'ordering': ('created_at',),
            },
        ),
        migrations.CreateModel(
            name='LedgerEntry',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('debit', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=14)),
                ('credit', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=14)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='entries', to='finance.ledgeraccount')),
                ('transaction', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='entries', to='finance.ledgertransaction')),
            ],
            options={
                'db_table': 'finance_ledger_entry',
            },
        ),
        migrations.CreateModel(
            name='PayoutRequest',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('beneficiary_name', models.CharField(max_length=180)),
                ('beneficiary_reference_last4', models.CharField(blank=True, max_length=4)),
                ('status', models.CharField(choices=[('requested', 'Requested'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('paid_externally', 'Paid externally'), ('failed', 'External payment failed')], default='requested', max_length=20)),
                ('external_reference', models.CharField(blank=True, max_length=180)),
                ('idempotency_key', models.CharField(max_length=128, unique=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('campaign', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='payout_requests', to='campaigns.campaign')),
                ('requested_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='payouts_requested', to=settings.AUTH_USER_MODEL)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='payouts_reviewed', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'finance_payout_request',
            },
        ),
        migrations.CreateModel(
            name='RefundRecord',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('reason', models.CharField(max_length=500)),
                ('status', models.CharField(choices=[('requested', 'Requested'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('processed', 'Processed externally'), ('failed', 'External processing failed')], default='requested', max_length=16)),
                ('external_reference', models.CharField(blank=True, max_length=180)),
                ('idempotency_key', models.CharField(max_length=128, unique=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('donation', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='refunds', to='finance.donationintent')),
                ('requested_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='refunds_requested', to=settings.AUTH_USER_MODEL)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='refunds_reviewed', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'finance_refund_record',
            },
        ),
        migrations.AddIndex(
            model_name='donationintent',
            index=models.Index(fields=['campaign', 'status'], name='fin_donation_camp_status_idx'),
        ),
        migrations.AddConstraint(
            model_name='donationintent',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='fin_donation_amount_positive'),
        ),
        migrations.AddConstraint(
            model_name='donationintent',
            constraint=models.CheckConstraint(condition=models.Q(('currency', 'NPR')), name='fin_donation_npr_only'),
        ),
        migrations.AddConstraint(
            model_name='ledgertransaction',
            constraint=models.CheckConstraint(condition=models.Q(('currency', 'NPR')), name='fin_transaction_npr_only'),
        ),
        migrations.AddConstraint(
            model_name='ledgerentry',
            constraint=models.CheckConstraint(condition=models.Q(('debit__gte', 0), ('credit__gte', 0)), name='fin_entry_nonnegative'),
        ),
        migrations.AddConstraint(
            model_name='ledgerentry',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('credit', 0), ('debit__gt', 0)), models.Q(('credit__gt', 0), ('debit', 0)), _connector='OR'), name='fin_entry_one_sided'),
        ),
        migrations.AddConstraint(
            model_name='payoutrequest',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='fin_payout_amount_positive'),
        ),
        migrations.AddConstraint(
            model_name='payoutrequest',
            constraint=models.CheckConstraint(condition=models.Q(('currency', 'NPR')), name='fin_payout_npr_only'),
        ),
        migrations.AddConstraint(
            model_name='refundrecord',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='fin_refund_amount_positive'),
        ),
    ]
