import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.accounts.decorators import role_required
from apps.accounts.models import UserProfile

from .forms import AlertConfigForm
from .models import AlertConfig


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
        messages.success(request, "Alert configuration updated.")
        return redirect("alerts:config")
    return render(request, "alerts/config.html", {"form": form, "config": config})
