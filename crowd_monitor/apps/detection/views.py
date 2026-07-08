import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import role_required
from apps.accounts.models import UserProfile
from apps.cameras.models import Camera

from .forms import ImageUploadForm, VideoUploadForm
from .models import DetectionLog
from .services import (
    absolute_media_path,
    generate_frames,
    get_detector,
    get_realtime_stats,
    get_video_task,
    save_uploaded_file,
    start_stream,
    stop_stream,
    submit_video_detection,
)


logger = logging.getLogger(__name__)
ALLOWED_ALL_ROLES = (UserProfile.ROLE_ADMIN, UserProfile.ROLE_OPERATOR, UserProfile.ROLE_VIEWER)
ALLOWED_DETECTION_ROLES = (UserProfile.ROLE_ADMIN, UserProfile.ROLE_OPERATOR)


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
def image_detection(request):
    form = ImageUploadForm(request.POST or None, request.FILES or None)
    context = {"form": form}
    if request.method == "POST" and form.is_valid():
        try:
            image_relative_path = save_uploaded_file(form.cleaned_data["image"], "uploads/images")
            detector = get_detector()
            result = detector.detect_image(str(absolute_media_path(image_relative_path)))
            detection_log = DetectionLog.objects.create(
                camera=None,
                source_type=DetectionLog.SOURCE_IMAGE,
                source_file=image_relative_path,
                people_count=result["people_count"],
                density_level=result["density_level"],
                frame_path=result["annotated_image_path"],
                processed_by=request.user,
            )
            context.update(
                {
                    "result": result,
                    "detection_log": detection_log,
                    "original_url": _media_url(image_relative_path),
                    "annotated_url": _media_url(result["annotated_image_path"]),
                }
            )
        except Exception as exc:
            logger.exception("Image detection failed.")
            messages.error(request, f"Image detection failed: {exc}")
    return render(request, "detection/image.html", context)


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
def video_detection(request):
    form = VideoUploadForm(request.POST or None, request.FILES or None)
    task_id = None
    if request.method == "POST" and form.is_valid():
        try:
            video_relative_path = save_uploaded_file(form.cleaned_data["video"], "uploads/videos")
            task_id = submit_video_detection(video_relative_path, request.user.id)
            messages.info(request, "Video queued for background processing.")
        except Exception as exc:
            logger.exception("Video upload failed.")
            messages.error(request, f"Video upload failed: {exc}")
    return render(request, "detection/video.html", {"form": form, "task_id": task_id})


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
def video_status(request, task_id):
    task = get_video_task(task_id)
    payload = dict(task)
    result = payload.get("result")
    if result:
        result = dict(result)
        result["annotated_video_url"] = _media_url(result.get("annotated_video_path", ""))
        result["log_url"] = f"/detection/logs/{result.get('detection_log_id')}/"
        payload["result"] = result
    return JsonResponse(payload)


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
def realtime_detection(request):
    cameras = Camera.objects.all().order_by("name")
    return render(request, "detection/realtime.html", {"cameras": cameras})


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
def stream_camera(request, camera_id):
    get_object_or_404(Camera, pk=camera_id)
    response = StreamingHttpResponse(
        generate_frames(camera_id, request.user.id),
        content_type="multipart/x-mixed-replace; boundary=frame",
    )
    response["Cache-Control"] = "no-cache"
    return response


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
def realtime_stats(request, camera_id):
    get_object_or_404(Camera, pk=camera_id)
    return JsonResponse(get_realtime_stats(camera_id))


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
@require_POST
def realtime_start(request, camera_id):
    get_object_or_404(Camera, pk=camera_id)
    start_stream(camera_id)
    return JsonResponse({"status": "STARTED"})


@login_required
@role_required(*ALLOWED_DETECTION_ROLES)
@require_POST
def realtime_stop(request, camera_id):
    get_object_or_404(Camera, pk=camera_id)
    stop_stream(camera_id)
    return JsonResponse({"status": "STOPPED"})


@login_required
@role_required(*ALLOWED_ALL_ROLES)
def detection_logs(request):
    logs = DetectionLog.objects.select_related("camera", "processed_by")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    density = request.GET.get("density")
    source_type = request.GET.get("source_type")

    if start_date:
        logs = logs.filter(timestamp__date__gte=start_date)
    if end_date:
        logs = logs.filter(timestamp__date__lte=end_date)
    if density:
        logs = logs.filter(density_level=density)
    if source_type:
        logs = logs.filter(source_type=source_type)

    paginator = Paginator(logs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "detection/logs.html",
        {
            "page_obj": page_obj,
            "density_choices": DetectionLog.DENSITY_CHOICES,
            "source_choices": DetectionLog.SOURCE_CHOICES,
            "query_string": query.urlencode(),
        },
    )


@login_required
@role_required(*ALLOWED_ALL_ROLES)
def log_detail(request, log_id):
    detection_log = get_object_or_404(DetectionLog.objects.select_related("camera", "processed_by"), pk=log_id)
    return render(
        request,
        "detection/log_detail.html",
        {"detection_log": detection_log, "frame_url": _media_url(detection_log.frame_path)},
    )


def _media_url(path):
    if not path:
        return ""
    return f"{settings.MEDIA_URL}{path}"
