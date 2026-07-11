import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import role_required
from apps.accounts.models import UserProfile

from .forms import CameraForm
from .models import Camera


logger = logging.getLogger(__name__)


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def camera_list(request):
    cameras = Camera.objects.all()
    return render(request, "cameras/list.html", {"cameras": cameras})


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def camera_create(request):
    form = CameraForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Camera created.")
        return redirect("cameras:list")
    return render(request, "cameras/form.html", {"form": form, "title": "Create Camera"})


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def camera_edit(request, camera_id):
    camera = get_object_or_404(Camera, pk=camera_id)
    form = CameraForm(request.POST or None, instance=camera)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Camera updated.")
        return redirect("cameras:list")
    return render(request, "cameras/form.html", {"form": form, "title": "Edit Camera", "camera": camera})


@login_required
@role_required(UserProfile.ROLE_ADMIN)
@require_POST
def camera_delete(request, camera_id):
    camera = get_object_or_404(Camera, pk=camera_id)
    camera.delete()
    messages.success(request, "Camera deleted.")
    return redirect("cameras:list")


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def camera_test(request, camera_id):
    camera = get_object_or_404(Camera, pk=camera_id)
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(_open_camera, camera)
    try:
        ok, message = future.result(timeout=15)
    except TimeoutError:
        ok, message = False, "Camera test timed out after 15 seconds."
    except Exception as exc:
        logger.exception("Camera test failed for camera %s.", camera_id)
        ok, message = False, str(exc)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)

    camera.status = Camera.STATUS_ONLINE if ok else Camera.STATUS_ERROR
    camera.save(update_fields=["status", "updated_at"])
    return JsonResponse({"status": camera.status, "message": message})


def _open_camera(camera):
    import cv2

    source = int(camera.source_url) if camera.source_type == Camera.SOURCE_WEBCAM and camera.source_url.isdigit() else camera.source_url
    cap = cv2.VideoCapture(source)
    try:
        if not cap.isOpened():
            return False, "Camera source could not be opened."
        ok, _ = cap.read()
        if not ok:
            return False, "Camera opened but no frame could be read."
        return True, "Camera is reachable."
    finally:
        cap.release()
