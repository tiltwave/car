from django.core.management.base import BaseCommand

from vehicles.models import PhotoObject
from vehicles.photo_storage import cleanup_object


class Command(BaseCommand):
    help = "Retry pending photo deletions and remove unattached uploads older than one hour."

    def handle(self, *args, **options):
        cleaned = 0
        for object_id in (
            PhotoObject.objects.exclude(state="live").values_list("pk", flat=True).iterator()
        ):
            cleaned += cleanup_object(object_id, abandoned=True)
        self.stdout.write(f"Removed {cleaned} unused photo object(s).")
