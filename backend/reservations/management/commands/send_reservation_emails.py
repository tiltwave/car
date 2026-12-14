from django.core.management.base import BaseCommand

from reservations.notifications import deliver_many, retryable_emails


class Command(BaseCommand):
    help = "Retry up to 100 pending/failed reservation email intents."

    def handle(self, **options):
        ids = list(retryable_emails().order_by("id").values_list("id", flat=True)[:100])
        deliver_many(ids)
        self.stdout.write(f"Processed {len(ids)} reservation email intents.")
