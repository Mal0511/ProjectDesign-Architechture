import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone

from .models import AlertConfig, AlertLog


logger = logging.getLogger(__name__)
_alert_executor = ThreadPoolExecutor(max_workers=2)


def send_crowd_alert(detection_log_id):
    from apps.detection.models import DetectionLog

    detection_log = DetectionLog.objects.select_related("camera", "processed_by").get(pk=detection_log_id)
    config = AlertConfig.get_active()
    cooldown_start = timezone.now() - timedelta(seconds=config.alert_cooldown_sec)
    recent_alert_exists = AlertLog.objects.filter(
        status=AlertLog.STATUS_SENT,
        sent_at__gte=cooldown_start,
    ).exists()
    if recent_alert_exists:
        logger.info("High density alert skipped because cooldown is active for detection %s.", detection_log_id)
        return {"status": "SKIPPED", "reason": "cooldown"}

    source_name = detection_log.camera.name if detection_log.camera else detection_log.source_type.lower()
    location = detection_log.camera.location if detection_log.camera else "Uploaded source"
    log_url = f"{settings.APP_BASE_URL.rstrip('/')}{reverse('detection:log_detail', args=[detection_log.id])}"
    timestamp = timezone.localtime(detection_log.timestamp).strftime("%Y-%m-%d %H:%M:%S")
    subject = f"[ALERT] High Crowd Density Detected - {source_name} - {timestamp}"
    body = "\n".join(
        [
            f"People count: {detection_log.people_count}",
            f"Density level: {detection_log.density_level}",
            f"Location: {location}",
            f"Timestamp: {timestamp}",
            f"Log detail: {log_url}",
        ]
    )

    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[config.alert_email],
            fail_silently=False,
        )
        AlertLog.objects.create(
            detection_log=detection_log,
            recipient=config.alert_email,
            subject=subject,
            status=AlertLog.STATUS_SENT,
        )
        return {"status": AlertLog.STATUS_SENT}
    except Exception as exc:
        logger.exception("Failed to send crowd alert for detection %s.", detection_log_id)
        AlertLog.objects.create(
            detection_log=detection_log,
            recipient=config.alert_email,
            subject=subject,
            status=AlertLog.STATUS_FAILED,
            error_message=str(exc),
        )
        return {"status": AlertLog.STATUS_FAILED, "error": str(exc)}


def queue_crowd_alert(detection_log_id):
    return _alert_executor.submit(send_crowd_alert, detection_log_id)
