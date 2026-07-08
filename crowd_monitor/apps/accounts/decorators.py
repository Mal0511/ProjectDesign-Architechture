from functools import wraps

from django.shortcuts import render


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            profile = getattr(request.user, "userprofile", None)
            if not request.user.is_authenticated:
                return render(request, "403.html", {"required_roles": roles}, status=403)
            if not profile or not profile.is_active or profile.role not in roles:
                return render(request, "403.html", {"required_roles": roles}, status=403)
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator
