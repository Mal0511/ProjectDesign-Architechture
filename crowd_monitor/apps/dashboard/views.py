from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.decorators import role_required
from apps.accounts.models import UserProfile
from apps.alerts.models import AlertLog
from apps.cameras.models import Camera
from apps.detection.models import DetectionLog


ALL_ROLES = (UserProfile.ROLE_ADMIN, UserProfile.ROLE_OPERATOR, UserProfile.ROLE_VIEWER)


@login_required
@role_required(*ALL_ROLES)
def index(request):
    today = timezone.localdate()
    context = {
        "detections_today": DetectionLog.objects.filter(timestamp__date=today).count(),
        "active_cameras": Camera.objects.filter(status=Camera.STATUS_ONLINE).count(),
        "latest_logs": DetectionLog.objects.select_related("camera", "processed_by")[:5],
        "alerts_today": AlertLog.objects.filter(sent_at__date=today).count(),
    }
    return render(request, "dashboard/index.html", context)


@login_required
@role_required(*ALL_ROLES)
def api_stats(request):
    today = timezone.localdate()
    now = timezone.now()
    since = now - timedelta(hours=24)
    current_hour = timezone.localtime(now).replace(minute=0, second=0, microsecond=0)
    hour_slots = [current_hour - timedelta(hours=offset) for offset in range(23, -1, -1)]

    hourly_totals = {}
    for timestamp, people_count in DetectionLog.objects.filter(timestamp__gte=since).values_list("timestamp", "people_count"):
        if timestamp is None:
            continue
        hour = timezone.localtime(timestamp).replace(minute=0, second=0, microsecond=0)
        total, count = hourly_totals.get(hour, (0, 0))
        hourly_totals[hour] = (total + people_count, count + 1)
    hourly_lookup = {
        hour: round(total / count, 2)
        for hour, (total, count) in hourly_totals.items()
        if count
    }

    density_rows = (
        DetectionLog.objects.filter(timestamp__date=today)
        .values("density_level")
        .annotate(total=Count("id"))
        .order_by("density_level")
    )
    density_lookup = {row["density_level"]: row["total"] for row in density_rows}

    return JsonResponse(
        {
            "hourly_labels": [hour.strftime("%H:00") for hour in hour_slots],
            "hourly_people_counts": [hourly_lookup.get(hour, 0) for hour in hour_slots],
            "density_labels": ["LOW", "MEDIUM", "HIGH"],
            "density_counts": [density_lookup.get(level, 0) for level in ["LOW", "MEDIUM", "HIGH"]],
            "totals": {
                "detections_today": DetectionLog.objects.filter(timestamp__date=today).count(),
                "active_cameras": Camera.objects.filter(status=Camera.STATUS_ONLINE).count(),
                "alerts_today": AlertLog.objects.filter(sent_at__date=today).count(),
            },
        }
    )
