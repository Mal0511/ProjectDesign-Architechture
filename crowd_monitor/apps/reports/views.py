import csv
from collections import Counter

from django.contrib.auth.decorators import login_required
from django.http import StreamingHttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.decorators import role_required
from apps.accounts.models import UserProfile
from apps.cameras.models import Camera
from apps.detection.models import DetectionLog


ALL_ROLES = (UserProfile.ROLE_ADMIN, UserProfile.ROLE_OPERATOR, UserProfile.ROLE_VIEWER)


@login_required
@role_required(*ALL_ROLES)
def index(request):
    logs = _filtered_logs(request)
    daily_counter = Counter()
    for timestamp in logs.values_list("timestamp", flat=True):
        if timestamp is not None:
            daily_counter[timezone.localtime(timestamp).date()] += 1
    daily_rows = sorted(daily_counter.items())
    summary = {
        "total_logs": logs.count(),
        "low": logs.filter(density_level=DetectionLog.DENSITY_LOW).count(),
        "medium": logs.filter(density_level=DetectionLog.DENSITY_MEDIUM).count(),
        "high": logs.filter(density_level=DetectionLog.DENSITY_HIGH).count(),
    }
    return render(
        request,
        "reports/index.html",
        {
            "logs": logs.select_related("camera")[:50],
            "summary": summary,
            "daily_labels": [day.strftime("%Y-%m-%d") for day, _ in daily_rows],
            "daily_counts": [total for _, total in daily_rows],
            "cameras": Camera.objects.all(),
            "density_choices": DetectionLog.DENSITY_CHOICES,
        },
    )


@login_required
@role_required(*ALL_ROLES)
def export(request):
    rows = _filtered_logs(request).select_related("camera").iterator(chunk_size=1000)
    response = StreamingHttpResponse(_csv_rows(rows), content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="crowd_detection_report.csv"'
    return response


def _filtered_logs(request):
    logs = DetectionLog.objects.select_related("camera").all()
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    camera_id = request.GET.get("camera")
    density = request.GET.get("density")
    if start_date:
        logs = logs.filter(timestamp__date__gte=start_date)
    if end_date:
        logs = logs.filter(timestamp__date__lte=end_date)
    if camera_id:
        logs = logs.filter(camera_id=camera_id)
    if density:
        logs = logs.filter(density_level=density)
    return logs.order_by("-timestamp")


def _csv_rows(rows):
    class Echo:
        def write(self, value):
            return value

    writer = csv.writer(Echo())
    yield writer.writerow(["Date", "Camera", "Source Type", "People Count", "Density Level", "Timestamp"])
    for log in rows:
        if log.timestamp is None:
            local_date = ""
            local_timestamp = ""
        else:
            local_value = timezone.localtime(log.timestamp)
            local_date = local_value.date().isoformat()
            local_timestamp = local_value.strftime("%Y-%m-%d %H:%M:%S")
        yield writer.writerow(
            [
                local_date,
                log.camera.name if log.camera else "",
                log.source_type,
                log.people_count,
                log.density_level,
                local_timestamp,
            ]
        )
