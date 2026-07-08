from django.conf import settings
from django.db import models, transaction
from django.db.models.signals import post_save
from django.dispatch import receiver


class DetectionLog(models.Model):
    SOURCE_IMAGE = "IMAGE"
    SOURCE_VIDEO = "VIDEO"
    SOURCE_REALTIME = "REALTIME"
    SOURCE_CHOICES = [
        (SOURCE_IMAGE, "Image"),
        (SOURCE_VIDEO, "Video"),
        (SOURCE_REALTIME, "Realtime"),
    ]

    DENSITY_LOW = "LOW"
    DENSITY_MEDIUM = "MEDIUM"
    DENSITY_HIGH = "HIGH"
    DENSITY_CHOICES = [
        (DENSITY_LOW, "Low"),
        (DENSITY_MEDIUM, "Medium"),
        (DENSITY_HIGH, "High"),
    ]

    camera = models.ForeignKey("cameras.Camera", null=True, blank=True, on_delete=models.SET_NULL)
    source_type = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    source_file = models.CharField(max_length=300, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    people_count = models.IntegerField()
    density_level = models.CharField(max_length=20, choices=DENSITY_CHOICES)
    frame_path = models.CharField(max_length=300, blank=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        db_table = "detection_logs"
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.source_type} {self.people_count} people at {self.timestamp:%Y-%m-%d %H:%M:%S}"


@receiver(post_save, sender=DetectionLog)
def trigger_high_density_alert(sender, instance, created, **kwargs):
    if created and instance.density_level == DetectionLog.DENSITY_HIGH:
        from apps.alerts.tasks import queue_crowd_alert

        transaction.on_commit(lambda: queue_crowd_alert(instance.id))
