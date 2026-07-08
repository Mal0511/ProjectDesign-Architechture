from django.conf import settings
from django.db import models


class AlertConfig(models.Model):
    low_threshold = models.IntegerField(default=10)
    medium_threshold = models.IntegerField(default=25)
    high_threshold = models.IntegerField(default=50)
    alert_email = models.EmailField(default="alerts@example.com")
    alert_cooldown_sec = models.IntegerField(default=300)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="updated_alert_configs",
    )

    class Meta:
        db_table = "alert_configs"
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Alert config high >= {self.high_threshold}"

    @classmethod
    def get_active(cls):
        config, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                "low_threshold": 10,
                "medium_threshold": 25,
                "high_threshold": 50,
                "alert_email": "alerts@example.com",
                "alert_cooldown_sec": 300,
            },
        )
        return config


class AlertLog(models.Model):
    STATUS_SENT = "SENT"
    STATUS_FAILED = "FAILED"
    STATUS_CHOICES = [
        (STATUS_SENT, "Sent"),
        (STATUS_FAILED, "Failed"),
    ]

    detection_log = models.ForeignKey("detection.DetectionLog", on_delete=models.CASCADE)
    sent_at = models.DateTimeField(auto_now_add=True)
    recipient = models.EmailField()
    subject = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = "alert_logs"
        ordering = ["-sent_at"]

    def __str__(self):
        return f"{self.status} to {self.recipient}"
