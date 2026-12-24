from django.core.management.base import BaseCommand
from apps.finance.models import LedgerAccount


class Command(BaseCommand):
    help = "Create the initial NPR financial chart-of-accounts records. Safe to rerun."

    def handle(self, *args, **options):
        accounts = [
            ("NPR-CASH-CLEARING", "Provider cash clearing", LedgerAccount.Kind.CASH_CLEARING),
            ("NPR-CAMPAIGN-PAYABLE", "Funds payable to campaigns", LedgerAccount.Kind.CAMPAIGN_PAYABLE),
            ("NPR-PLATFORM-REVENUE", "Platform earned revenue", LedgerAccount.Kind.PLATFORM_REVENUE),
            ("NPR-REFUND-PAYABLE", "Approved refunds payable", LedgerAccount.Kind.REFUND_PAYABLE),
            ("NPR-PAYOUT-PAYABLE", "Approved payouts payable", LedgerAccount.Kind.PAYOUT_PAYABLE),
        ]
        for code, name, kind in accounts:
            account, created = LedgerAccount.objects.get_or_create(
                code=code, defaults={"name": name, "kind": kind, "currency": "NPR"}
            )
            if not created and (account.name != name or account.kind != kind or account.currency != "NPR"):
                self.stderr.write(self.style.WARNING(f"Skipped existing account with differing setup: {code}"))
            else:
                self.stdout.write(f"{'Created' if created else 'Exists'}: {code}")
