"""Create (or promote) a platform administrator who can sign in straight away."""
from getpass import getpass

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import StaffRoleAssignment, User


class Command(BaseCommand):
    help = "Create an administrator (verified email, staff + superuser, Administrator role). Re-running on an existing email promotes it."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--name", default="Platform Admin", help="Display name")
        parser.add_argument("--password", help="Omit to be prompted (recommended; avoids shell history)")

    @transaction.atomic
    def handle(self, *args, **opts):
        email = opts["email"].strip().lower()
        user = User.objects.filter(email=email).first()
        password = opts["password"]
        if user is None:
            if not password:
                password = getpass("Password: ")
                if password != getpass("Password (again): "):
                    raise CommandError("Passwords did not match.")
            try:
                validate_password(password, user=User(email=email, display_name=opts["name"]))
            except ValidationError as exc:
                raise CommandError("Weak password: " + " ".join(exc.messages)) from exc
            user = User.objects.create_user(email=email, password=password, display_name=opts["name"])
            created = True
        else:
            created = False
            if password:
                user.set_password(password)
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.email_verified_at = user.email_verified_at or timezone.now()
        user.save()
        grant, new_grant = StaffRoleAssignment.objects.get_or_create(
            user=user, role=StaffRoleAssignment.Role.ADMINISTRATOR, revoked_at__isnull=True,
            defaults={"granted_by": user, "reason": "Bootstrap administrator created with manage.py create_admin"},
        )
        self.stdout.write(self.style.SUCCESS(
            f"{'Created' if created else 'Promoted'} administrator {email}"
            f"{' and granted the Administrator role' if new_grant else ' (Administrator role already active)'}."
        ))
<<<<<<< HEAD
        self.stdout.write("Sign in at /login, then open /admin.")
=======
        self.stdout.write("Sign in at /login, then open /admin.") 
>>>>>>> 822b576c2a02a0623de01d13a8c10d94488a71b2
