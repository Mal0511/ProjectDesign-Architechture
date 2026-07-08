from django.urls import path

from . import views


app_name = "detection"

urlpatterns = [
    path("image/", views.image_detection, name="image"),
    path("video/", views.video_detection, name="video"),
    path("video/status/<str:task_id>/", views.video_status, name="video_status"),
    path("realtime/", views.realtime_detection, name="realtime"),
    path("stream/<int:camera_id>/", views.stream_camera, name="stream"),
    path("realtime/stats/<int:camera_id>/", views.realtime_stats, name="realtime_stats"),
    path("realtime/start/<int:camera_id>/", views.realtime_start, name="realtime_start"),
    path("realtime/stop/<int:camera_id>/", views.realtime_stop, name="realtime_stop"),
    path("logs/", views.detection_logs, name="logs"),
    path("logs/<int:log_id>/", views.log_detail, name="log_detail"),
]
