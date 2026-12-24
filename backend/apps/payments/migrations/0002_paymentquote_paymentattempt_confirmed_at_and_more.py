import django.db.models.deletion
import django.utils.timezone
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('campaigns', '0002_campaign_beneficiary_consent_and_more'),
        ('finance', '0002_donationintentaddon_settlementreconciliation_and_more'),
        ('payments', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PaymentQuote',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('subtotal', models.DecimalField(decimal_places=2, max_digits=14)),
                ('platform_fee', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=14)),
                ('processing_fee', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=14)),
                ('total', models.DecimalField(decimal_places=2, max_digits=14)),
                ('line_items', models.JSONField(default=list)),
                ('selected_add_ons', models.JSONField(blank=True, default=list)),
                ('is_anonymous', models.BooleanField(default=False)),
                ('donor_display_name', models.CharField(blank=True, max_length=120)),
                ('message_to_creator', models.CharField(blank=True, max_length=500)),
                ('status', models.CharField(choices=[('open', 'Open'), ('consumed', 'Consumed'), ('expired', 'Expired')], default='open', max_length=12)),
                ('expires_at', models.DateTimeField()),
                ('consumed_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
            ],
            options={
                'db_table': 'payments_quote',
                'ordering': ('-created_at',),
            },
        ),
        migrations.AddField(
            model_name='paymentattempt',
            name='confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='paymentattempt',
            name='failure_reason',
            field=models.CharField(blank=True, max_length=500),
        ),
        migrations.AddConstraint(
            model_name='paymentattempt',
            constraint=models.UniqueConstraint(condition=models.Q(('provider_reference', ''), _negated=True), fields=('provider', 'provider_reference'), name='pay_provider_ref_uniq'),
        ),
        migrations.AddField(
            model_name='paymentquote',
            name='campaign',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='payment_quotes', to='campaigns.campaign'),
        ),
        migrations.AddField(
            model_name='paymentquote',
            name='reward_tier',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='payment_quotes', to='campaigns.campaignrewardtier'),
        ),
        migrations.AddField(
            model_name='paymentquote',
            name='supporter',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='payment_quotes', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddConstraint(
            model_name='paymentquote',
            constraint=models.CheckConstraint(condition=models.Q(('currency', 'NPR')), name='pay_quote_npr_only'),
        ),
        migrations.AddConstraint(
            model_name='paymentquote',
            constraint=models.CheckConstraint(condition=models.Q(('subtotal__gt', 0)), name='pay_quote_subtotal_positive'),
        ),
        migrations.AddConstraint(
            model_name='paymentquote',
            constraint=models.CheckConstraint(condition=models.Q(('platform_fee__gte', 0), ('processing_fee__gte', 0)), name='pay_quote_fees_nonnegative'),
        ),
        migrations.AddConstraint(
            model_name='paymentquote',
            constraint=models.CheckConstraint(condition=models.Q(('total__gt', 0)), name='pay_quote_total_positive'),
        ),
    ]
