from django.conf import settings
from django.db import models


class Dataset(models.Model):
    """One uploaded orders file. At most one is active at a time."""
    name = models.CharField(max_length=200)
    file = models.FileField(upload_to="datasets/")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.uploaded_at:%d %b %Y %H:%M})"
