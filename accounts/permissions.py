from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages
from accounts.models import UserProfile


def role_required(*allowed_roles):
    """
    Decorator to restrict view access to specific roles.
    Superusers always pass.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            profile = getattr(request.user, 'profile', None)
            if not profile or profile.role not in allowed_roles:
                messages.error(request, "You do not have permission to access that page.")
                return redirect('accounts:dashboard_redirect')

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def citizen_required(view_func):
    return role_required(UserProfile.ROLE_CITIZEN)(view_func)


def staff_required(view_func):
    return role_required(UserProfile.ROLE_STAFF, UserProfile.ROLE_HEALTH_ADMIN, UserProfile.ROLE_SYS_ADMIN)(view_func)


def health_admin_required(view_func):
    return role_required(UserProfile.ROLE_HEALTH_ADMIN, UserProfile.ROLE_SYS_ADMIN)(view_func)


def can_view_report(user, report):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    if not profile:
        return False
    if profile.is_admin_or_higher:
        return True
    if profile.is_facility_staff:
        return profile.assigned_facility_id == report.facility_id
    if profile.is_citizen:
        return report.citizen_id == user.id
    return False


def can_edit_facility(user, facility):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    if not profile:
        return False
    if profile.is_admin_or_higher:
        return True
    if profile.is_facility_staff:
        return profile.assigned_facility_id == facility.id
    return False
