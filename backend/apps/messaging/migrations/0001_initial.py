import uuid

from django.conf import settings
from django.db import migrations, models
from django.db.models import CASCADE

User = settings.AUTH_USER_MODEL


class Migration(migrations.Migration):
    initial = True
    dependencies = [("campaigns", "__first__"), migrations.swappable_dependency(User)]
    operations = [
        migrations.CreateModel("Conversation", [
            ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("campaign", models.ForeignKey("campaigns.campaign", CASCADE, related_name="conversations")),
            ("investor", models.ForeignKey(User, CASCADE, related_name="conversations")),
        ]),
        migrations.AddConstraint("conversation", models.UniqueConstraint(fields=("campaign", "investor"), name="msg_one_per_investor")),
        migrations.CreateModel("Message", [
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("body", models.CharField(max_length=2000)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("read_at", models.DateTimeField(blank=True, null=True)),
            ("conversation", models.ForeignKey("messaging.conversation", CASCADE, related_name="messages")),
            ("sender", models.ForeignKey(User, CASCADE, related_name="+")),
        ]),
    ]
