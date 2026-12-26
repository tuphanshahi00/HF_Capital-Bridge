from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.campaigns.models import Campaign, CampaignReviewEvent

NOTE = "Please complete your project details and documents, then submit it for review."


class Command(BaseCommand):
    help = "Unpublish projects that went live without admin approval and ask creators to submit them for review."

    def add_arguments(self, parser):
        parser.add_argument("slugs", nargs="*")
        parser.add_argument("--all", action="store_true", help="Apply to every unapproved public project")

    @transaction.atomic
    def handle(self, *args, **options):
        approved = CampaignReviewEvent.objects.filter(decision=CampaignReviewEvent.Decision.APPROVED).values("campaign_id")
        rows = Campaign.objects.filter(status=Campaign.Status.PUBLISHED).exclude(pk__in=approved)
        if options["slugs"]:
            rows = rows.filter(slug__in=options["slugs"])
        rows = list(rows)
        for campaign in rows:
            self.stdout.write(f"{campaign.slug}  |  {campaign.title}")
        if not (options["slugs"] or options["all"]):
            self.stdout.write(f"{len(rows)} unapproved public project(s). Nothing changed. Pass slugs or --all.")
            return
        if options["slugs"] and len(rows) != len(set(options["slugs"])):
            raise CommandError("Some slugs are not unapproved public projects. Nothing changed.")
        for campaign in rows:
            campaign.status = Campaign.Status.CHANGES_REQUESTED
            campaign.published_at = None
            campaign.review_note = NOTE
            campaign.save(update_fields=["status", "published_at", "review_note", "updated_at"])
            campaign.media_items.update(is_public=False)
            campaign.faqs.update(is_public=False)
            campaign.updates.update(is_public=False)
        self.stdout.write(self.style.SUCCESS(f"{len(rows)} project(s) taken off the website."))
