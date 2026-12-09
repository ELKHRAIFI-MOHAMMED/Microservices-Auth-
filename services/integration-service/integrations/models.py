from django.db import models


class Integration(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PENDING = "pending", "Pending"
        ERROR = "error", "Error"

    user_id = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=120)
    provider = models.CharField(max_length=80)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
