from django.db import models


class Camera(models.Model):
    SOURCE_WEBCAM = "WEBCAM"
    SOURCE_RTSP = "RTSP"
    SOURCE_FILE = "FILE"
    SOURCE_CHOICES = [
        (SOURCE_WEBCAM, "Webcam"),
        (SOURCE_RTSP, "RTSP"),
        (SOURCE_FILE, "File"),
    ]

    STATUS_ONLINE = "ONLINE"
    STATUS_OFFLINE = "OFFLINE"
    STATUS_ERROR = "ERROR"
    STATUS_CHOICES = [
        (STATUS_ONLINE, "Online"),
        (STATUS_OFFLINE, "Offline"),
        (STATUS_ERROR, "Error"),
    ]

    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    source_type = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    source_url = models.CharField(max_length=300)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OFFLINE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cameras"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} - {self.location}"
