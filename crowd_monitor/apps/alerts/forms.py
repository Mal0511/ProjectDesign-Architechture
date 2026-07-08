from django import forms

from .models import AlertConfig


class AlertConfigForm(forms.ModelForm):
    class Meta:
        model = AlertConfig
        fields = [
            "low_threshold",
            "medium_threshold",
            "high_threshold",
            "alert_email",
            "alert_cooldown_sec",
        ]
        widgets = {
            "low_threshold": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "medium_threshold": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "high_threshold": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "alert_email": forms.EmailInput(attrs={"class": "form-control"}),
            "alert_cooldown_sec": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
        }

    def clean(self):
        cleaned = super().clean()
        low = cleaned.get("low_threshold")
        medium = cleaned.get("medium_threshold")
        high = cleaned.get("high_threshold")
        cooldown = cleaned.get("alert_cooldown_sec")

        if any(value is not None and value <= 0 for value in [low, medium, high, cooldown]):
            raise forms.ValidationError("Thresholds and cooldown must be positive integers.")
        if low is not None and medium is not None and high is not None and not (low < medium < high):
            raise forms.ValidationError("Thresholds must satisfy low < medium < high.")
        return cleaned
