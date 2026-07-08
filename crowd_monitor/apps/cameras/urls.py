from django.urls import path

from . import views


app_name = "cameras"

urlpatterns = [
    path("", views.camera_list, name="list"),
    path("create/", views.camera_create, name="create"),
    path("edit/<int:camera_id>/", views.camera_edit, name="edit"),
    path("delete/<int:camera_id>/", views.camera_delete, name="delete"),
    path("test/<int:camera_id>/", views.camera_test, name="test"),
]
