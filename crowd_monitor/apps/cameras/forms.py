from django import forms

from .models import Camera


class CameraForm(forms.ModelForm):
    class Meta:
        model = Camera
        fields = ["name", "location", "source_type", "source_url", "status"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
            "source_type": forms.Select(attrs={"class": "form-select"}),
            "source_url": forms.TextInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_source_url(self):
        source_url = self.cleaned_data["source_url"].strip()
        source_type = self.cleaned_data.get("source_type")
        if source_type == Camera.SOURCE_WEBCAM and not source_url.isdigit():
            raise forms.ValidationError("Webcam source must be a numeric index such as 0.")
        if source_type == Camera.SOURCE_RTSP and not source_url.lower().startswith("rtsp://"):
            raise forms.ValidationError("RTSP source must start with rtsp://.")
        return source_url
