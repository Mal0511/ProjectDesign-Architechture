import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.storage import default_storage
from django.utils import timezone

from apps.cameras.models import Camera

from .ai_engine import CrowdDetector
from .models import DetectionLog


logger = logging.getLogger(__name__)

_detector = None
_detector_lock = threading.Lock()
_video_executor = ThreadPoolExecutor(max_workers=2)
VIDEO_TASKS = {}
STREAM_STATES = {}
STREAM_LOCK = threading.Lock()


def get_detector():
    global _detector
    with _detector_lock:
        if _detector is None:
            _detector = CrowdDetector(settings.YOLO_MODEL_PATH, settings.YOLO_CONFIDENCE)
        return _detector


def save_uploaded_file(upload, folder):
    original_name = Path(upload.name).name
    relative_path = f"{folder.strip('/')}/{uuid.uuid4().hex}_{original_name}"
    return default_storage.save(relative_path, upload)


def absolute_media_path(relative_path):
    return Path(settings.MEDIA_ROOT) / relative_path


def submit_video_detection(video_relative_path, user_id):
    task_id = uuid.uuid4().hex
    VIDEO_TASKS[task_id] = {
        "state": "PENDING",
        "message": "Queued",
        "progress": 0,
        "result": None,
        "error": "",
    }
    _video_executor.submit(_run_video_detection, task_id, video_relative_path, user_id)
    return task_id


def get_video_task(task_id):
    return VIDEO_TASKS.get(task_id, {"state": "UNKNOWN", "message": "Task not found.", "progress": 0})


def _run_video_detection(task_id, video_relative_path, user_id):
    VIDEO_TASKS[task_id].update({"state": "RUNNING", "message": "Processing video", "progress": 25})
    try:
        detector = get_detector()
        source_path = absolute_media_path(video_relative_path)
        output_relative_path = f"uploads/annotated/videos/{uuid.uuid4().hex}.mp4"
        output_path = absolute_media_path(output_relative_path)
        stats = detector.detect_video(str(source_path), str(output_path))
        user = User.objects.filter(pk=user_id).first()
        density_level = detector.get_density_level(stats["peak_count"], _active_config())
        detection_log = DetectionLog.objects.create(
            camera=None,
            source_type=DetectionLog.SOURCE_VIDEO,
            source_file=video_relative_path,
            people_count=stats["peak_count"],
            density_level=density_level,
            frame_path=stats["annotated_video_path"],
            processed_by=user,
        )
        stats["density_level"] = density_level
        stats["detection_log_id"] = detection_log.id
        VIDEO_TASKS[task_id].update(
            {
                "state": "DONE",
                "message": "Video processed",
                "progress": 100,
                "result": stats,
                "error": "",
            }
        )
    except Exception as exc:
        logger.exception("Video detection task %s failed.", task_id)
        VIDEO_TASKS[task_id].update(
            {
                "state": "FAILED",
                "message": "Video processing failed",
                "progress": 100,
                "error": str(exc),
            }
        )


def start_stream(camera_id):
    with STREAM_LOCK:
        STREAM_STATES[camera_id] = {
            "active": True,
            "people_count": 0,
            "density_level": "LOW",
            "updated_at": timezone.now().isoformat(),
            "message": "Starting",
        }


def stop_stream(camera_id):
    with STREAM_LOCK:
        state = STREAM_STATES.setdefault(camera_id, {})
        state["active"] = False
        state["message"] = "Stopped"


def get_realtime_stats(camera_id):
    with STREAM_LOCK:
        state = STREAM_STATES.get(camera_id)
        if not state:
            return {"active": False, "people_count": 0, "density_level": "LOW", "message": "Idle"}
        return dict(state)


def generate_frames(camera_id, user_id=None):
    cv2 = _cv2()
    camera = Camera.objects.get(pk=camera_id)
    start_stream(camera_id)
    cap = cv2.VideoCapture(_camera_source(camera))
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not cap.isOpened():
        camera.status = Camera.STATUS_ERROR
        camera.save(update_fields=["status", "updated_at"])
        _update_stream_state(camera_id, active=False, message="Camera could not be opened")
        return

    camera.status = Camera.STATUS_ONLINE
    camera.save(update_fields=["status", "updated_at"])
    detector = get_detector()
    last_log_time = 0
    user = User.objects.filter(pk=user_id).first() if user_id else None

    try:
        while _stream_is_active(camera_id):
            ok, frame = cap.read()
            if not ok:
                _update_stream_state(camera_id, active=False, message="Camera frame read failed")
                break

            detection = detector.detect_frame(frame)
            annotated_frame = detection["annotated_frame"]
            now = time.time()
            _update_stream_state(
                camera_id,
                active=True,
                people_count=detection["people_count"],
                density_level=detection["density_level"],
                message="Running",
            )

            if now - last_log_time >= 30:
                frame_path = _save_realtime_frame(cv2, camera_id, annotated_frame)
                DetectionLog.objects.create(
                    camera=camera,
                    source_type=DetectionLog.SOURCE_REALTIME,
                    source_file=camera.source_url,
                    people_count=detection["people_count"],
                    density_level=detection["density_level"],
                    frame_path=frame_path,
                    processed_by=user,
                )
                last_log_time = now

            ok, buffer = cv2.imencode(".jpg", annotated_frame)
            if not ok:
                continue
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
    except Exception:
        logger.exception("Realtime stream failed for camera %s.", camera_id)
        _update_stream_state(camera_id, active=False, message="Stream failed")
    finally:
        cap.release()
        if camera.status != Camera.STATUS_ERROR:
            camera.status = Camera.STATUS_OFFLINE
            camera.save(update_fields=["status", "updated_at"])
        stop_stream(camera_id)


def _stream_is_active(camera_id):
    with STREAM_LOCK:
        return STREAM_STATES.get(camera_id, {}).get("active", False)


def _update_stream_state(camera_id, **updates):
    with STREAM_LOCK:
        state = STREAM_STATES.setdefault(camera_id, {})
        state.update(updates)
        state["updated_at"] = timezone.now().isoformat()


def _camera_source(camera):
    if camera.source_type == Camera.SOURCE_WEBCAM and camera.source_url.isdigit():
        return int(camera.source_url)
    return camera.source_url


def _save_realtime_frame(cv2, camera_id, frame):
    output_dir = Path(settings.MEDIA_ROOT) / "uploads" / "annotated" / "realtime"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"camera_{camera_id}_{uuid.uuid4().hex[:8]}.jpg"
    cv2.imwrite(str(output_path), frame)
    return str(output_path.relative_to(settings.MEDIA_ROOT)).replace("\\", "/")


def _active_config():
    from apps.alerts.models import AlertConfig

    return AlertConfig.get_active()


def _cv2():
    import cv2

    return cv2
