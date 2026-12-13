from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

ROLES = ["Analyst", "Viewer"]


class Command(BaseCommand):
    help = "Create the Analyst and Viewer groups."

    def handle(self, *args, **options):
        for name in ROLES:
            _, created = Group.objects.get_or_create(name=name)
            self.stdout.write(
                f"{'Created' if created else 'Already exists'}: {name}")
