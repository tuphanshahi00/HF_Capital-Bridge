"""Publish projects that are stuck waiting in the old review flow. Drafts are left private."""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.campaigns.models import Campaign
from apps.campaigns.views import publish_campaign


class Command(BaseCommand):
    help = "List submitted, under-review and approved projects. Use --list to preview."

    def add_arguments(self, parser):
        parser.add_argument("--list", action="store_true", help="Show what would be published")

    @transaction.atomic
    def handle(self, *args, **options):
        from django.conf import settings
        from django.core.management.base import CommandError
        if not settings.CAMPAIGN_INSTANT_PUBLISH and not options["list"]:
            raise CommandError("Admin review is on: approve projects in the admin panel instead.")
        stuck = Campaign.objects.select_for_update(of=("self",)).filter(status__in=(
            Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW, Campaign.Status.APPROVED))
        for campaign in stuck:
            self.stdout.write(f"{campaign.status:13} {campaign.category:12} {campaign.title}")
            if not options["list"]:
                publish_campaign(campaign)
        self.stdout.write(self.style.SUCCESS(f"{len(stuck)} project(s) {'found' if options['list'] else 'published'}."))
