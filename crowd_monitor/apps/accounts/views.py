import logging

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import role_required
from .forms import LoginForm, UserCreateForm, UserProfileForm
from .models import UserProfile


logger = logging.getLogger(__name__)


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:index")

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        username = form.cleaned_data["username"]
        password = form.cleaned_data["password"]
        user = authenticate(request, username=username, password=password)
        if user is None:
            messages.error(request, "Invalid credentials")
        elif not user.is_active or not getattr(user, "userprofile", None) or not user.userprofile.is_active:
            messages.error(request, "Account disabled")
        else:
            login(request, user)
            return redirect("dashboard:index")

    return render(request, "accounts/login.html", {"form": form})


@login_required
@role_required(UserProfile.ROLE_ADMIN, UserProfile.ROLE_OPERATOR, UserProfile.ROLE_VIEWER)
def logout_view(request):
    logout(request)
    return redirect("accounts:login")


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def manage_users(request):
    users = User.objects.select_related("userprofile").order_by("username")
    return render(request, "accounts/manage_users.html", {"users": users, "mode": "list"})


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def create_user(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "User created.")
        return redirect("accounts:manage_users")
    return render(request, "accounts/manage_users.html", {"form": form, "mode": "create"})


@login_required
@role_required(UserProfile.ROLE_ADMIN)
def edit_user(request, user_id):
    user = get_object_or_404(User.objects.select_related("userprofile"), pk=user_id)
    form = UserProfileForm(request.POST or None, instance=user.userprofile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "User updated.")
        return redirect("accounts:manage_users")
    return render(request, "accounts/manage_users.html", {"form": form, "edited_user": user, "mode": "edit"})


@login_required
@role_required(UserProfile.ROLE_ADMIN)
@require_POST
def delete_user(request, user_id):
    user = get_object_or_404(User.objects.select_related("userprofile"), pk=user_id)
    if user.id == request.user.id:
        messages.error(request, "You cannot delete your own account.")
        return redirect("accounts:manage_users")
    user.is_active = False
    user.save(update_fields=["is_active"])
    user.userprofile.is_active = False
    user.userprofile.save(update_fields=["is_active"])
    messages.success(request, "User deactivated.")
    return redirect("accounts:manage_users")
