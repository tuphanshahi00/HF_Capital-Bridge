import django.db.models.deletion
import django.utils.timezone
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('finance', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='PaymentAttempt',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('provider', models.CharField(choices=[('mock', 'Mock sandbox'), ('esewa', 'eSewa (not configured)'), ('khalti', 'Khalti (not configured)'), ('fonepay', 'Fonepay (not configured)'), ('connectips', 'connectIPS (not configured)')], max_length=16)),
                ('status', models.CharField(choices=[('created', 'Created'), ('pending', 'Pending'), ('succeeded', 'Succeeded'), ('failed', 'Failed'), ('cancelled', 'Cancelled'), ('expired', 'Expired')], default='created', max_length=16)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=14)),
                ('currency', models.CharField(default='NPR', max_length=3)),
                ('merchant_reference', models.CharField(max_length=80, unique=True)),
                ('idempotency_key', models.CharField(max_length=128, unique=True)),
                ('provider_reference', models.CharField(blank=True, max_length=180)),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('donation', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='payment_attempts', to='finance.donationintent')),
            ],
            options={
                'db_table': 'payments_attempt',
                'ordering': ('-created_at',),
            },
        ),
        migrations.CreateModel(
            name='ProviderEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('provider', models.CharField(choices=[('mock', 'Mock sandbox'), ('esewa', 'eSewa (not configured)'), ('khalti', 'Khalti (not configured)'), ('fonepay', 'Fonepay (not configured)'), ('connectips', 'connectIPS (not configured)')], max_length=16)),
                ('event_id', models.CharField(max_length=180)),
                ('payload_sha256', models.CharField(max_length=64)),
                ('signature_valid', models.BooleanField(default=False)),
                ('processing_status', models.CharField(choices=[('received', 'Received'), ('verified', 'Verified'), ('rejected', 'Rejected'), ('processed', 'Processed')], default='received', max_length=16)),
                ('received_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
                ('attempt', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='events', to='payments.paymentattempt')),
            ],
            options={
                'db_table': 'payments_provider_event',
                'ordering': ('-received_at',),
            },
        ),
        migrations.AddConstraint(
            model_name='paymentattempt',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gt', 0)), name='pay_attempt_amount_positive'),
        ),
        migrations.AddConstraint(
            model_name='paymentattempt',
            constraint=models.CheckConstraint(condition=models.Q(('currency', 'NPR')), name='pay_attempt_npr_only'),
        ),
        migrations.AddConstraint(
            model_name='providerevent',
            constraint=models.UniqueConstraint(fields=('provider', 'event_id'), name='uniq_provider_event_id'),
        ),
    ]
