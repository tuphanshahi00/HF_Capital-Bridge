from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Send a diagnostic email using the configured Capital Bridge email backend."

    def add_arguments(self, parser):
        parser.add_argument("recipient", help="Email address to receive the diagnostic message")

    def handle(self, *args, **options):
        backend = settings.EMAIL_BACKEND
        is_console = backend == "django.core.mail.backends.console.EmailBackend"

        self.stdout.write(f"Email backend: {backend}")
        self.stdout.write(f"From address: {settings.DEFAULT_FROM_EMAIL}")
        if is_console:
            self.stdout.write(self.style.WARNING(
                "Console mode is enabled. The message will print in this terminal; "
                "it will NOT be delivered to the recipient's inbox."
            ))
        elif backend == "django.core.mail.backends.smtp.EmailBackend":
            self.stdout.write(f"SMTP host: {settings.EMAIL_HOST}:{settings.EMAIL_PORT}")
            self.stdout.write(f"SMTP username configured: {'yes' if settings.EMAIL_HOST_USER else 'no'}")
            self.stdout.write(f"SMTP password configured: {'yes' if settings.EMAIL_HOST_PASSWORD else 'no'}")

        try:
            sent = send_mail(
                subject="Capital Bridge email configuration test",
                message=(
                    "This is a diagnostic email from Capital Bridge. "
                    "If you received it, the configured email backend accepted the message."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[options["recipient"]],
                fail_silently=False,
            )
        except Exception as exc:
            raise CommandError(
                f"Email delivery failed ({type(exc).__name__}): {exc}. "
                "Check EMAIL_SETUP.md and the backend terminal output."
            ) from exc

        if sent != 1:
            raise CommandError(f"Email backend accepted {sent} messages; expected exactly 1.")

        if is_console:
            self.stdout.write(self.style.WARNING(
                "Django printed the diagnostic email above. Configure SMTP to deliver real inbox email."
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                "The email backend accepted the message. Check the recipient inbox and spam folder."
            ))
