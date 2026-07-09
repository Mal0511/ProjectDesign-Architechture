import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import role_required
from apps.accounts.models import UserProfile

from .forms import AlertConfigForm
from .models import AlertConfig, AlertLog


logger = logging.getLogger(__name__)


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def config_view(request):
    config = AlertConfig.get_active()
    form = AlertConfigForm(request.POST or None, instance=config)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        saved.updated_by = request.user
        saved.save()
        messages.success(request, "Alert configuration updated. Use Send Test Email to verify SMTP delivery.")
        return redirect("alerts:config")
    recent_alerts = AlertLog.objects.select_related("detection_log", "detection_log__camera")[:10]
    return render(request, "alerts/config.html", {"form": form, "config": config, "recent_alerts": recent_alerts})


@login_required
@role_required(UserProfile.ROLE_ADMIN)
@require_POST
def test_email(request):
    config = AlertConfig.get_active()
    missing = []
    if not settings.EMAIL_HOST:
        missing.append("EMAIL_HOST")
    if not settings.EMAIL_HOST_USER or settings.EMAIL_HOST_USER == "your@gmail.com":
        missing.append("EMAIL_HOST_USER")
    if not settings.EMAIL_HOST_PASSWORD or settings.EMAIL_HOST_PASSWORD == "your-app-password":
        missing.append("EMAIL_HOST_PASSWORD")
    if missing:
        messages.error(request, f"SMTP is not configured: {', '.join(missing)}.")
        return redirect("alerts:config")

    try:
        send_mail(
            subject="[TEST] Crowd Monitor Email Alert",
            message=(
                "This is a test email from Crowd Monitor.\n\n"
                f"Recipient: {config.alert_email}\n"
                f"Dashboard: {settings.APP_BASE_URL.rstrip('/')}/dashboard/"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[config.alert_email],
            fail_silently=False,
        )
    except Exception as exc:
        logger.exception("Alert test email failed.")
        messages.error(request, f"Test email failed: {exc}")
    else:
        messages.success(request, f"Test email sent to {config.alert_email}.")
    return redirect("alerts:config")
