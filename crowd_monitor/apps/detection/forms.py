from pathlib import Path

from django import forms


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov"}
IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
VIDEO_MIME_TYPES = {"video/mp4", "video/x-msvideo", "video/quicktime", "application/octet-stream"}


class ImageUploadForm(forms.Form):
    image = forms.FileField(widget=forms.FileInput(attrs={"class": "form-control", "accept": ".jpg,.jpeg,.png,.webp"}))

    def clean_image(self):
        upload = self.cleaned_data["image"]
        suffix = Path(upload.name).suffix.lower()
        if suffix not in IMAGE_EXTENSIONS:
            raise forms.ValidationError("Only jpg, png, and webp images are supported.")
        if upload.content_type not in IMAGE_MIME_TYPES:
            raise forms.ValidationError("The uploaded file is not a supported image type.")
        if upload.size > 10 * 1024 * 1024:
            raise forms.ValidationError("Image uploads must be 10MB or smaller.")
        return upload


class VideoUploadForm(forms.Form):
    video = forms.FileField(widget=forms.FileInput(attrs={"class": "form-control", "accept": ".mp4,.avi,.mov"}))

    def clean_video(self):
        upload = self.cleaned_data["video"]
        suffix = Path(upload.name).suffix.lower()
        if suffix not in VIDEO_EXTENSIONS:
            raise forms.ValidationError("Only mp4, avi, and mov videos are supported.")
        if upload.content_type not in VIDEO_MIME_TYPES:
            raise forms.ValidationError("The uploaded file is not a supported video type.")
        if upload.size > 100 * 1024 * 1024:
            raise forms.ValidationError("Video uploads must be 100MB or smaller.")
        return upload
