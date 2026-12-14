import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create or update the demo Viewer login (password from DEMO_VIEWER_PASSWORD)."

    def handle(self, *args, **options):
        password = os.environ.get("DEMO_VIEWER_PASSWORD")
        if not password:
            self.stdout.write("DEMO_VIEWER_PASSWORD is not set; skipping.")
            return

        user, created = get_user_model().objects.get_or_create(username="demo_viewer")
        user.set_password(password)
        user.save()
        viewer_group, _ = Group.objects.get_or_create(name="Viewer")
        user.groups.add(viewer_group)
        self.stdout.write(
            f"{'Created' if created else 'Updated'} user demo_viewer.")
