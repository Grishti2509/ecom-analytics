from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def is_analyst(user):
    """Admins and members of the Analyst group may upload data."""
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name="Analyst").exists()
    )


def analyst_required(view):
    """Like @login_required, but also requires the Analyst role (else 403)."""
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_analyst(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def role_context(request):
    """Makes `is_analyst` available in every template."""
    return {"is_analyst": is_analyst(request.user)}
