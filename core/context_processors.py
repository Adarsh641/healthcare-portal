from django.conf import settings

def portal_context(request):
    unread_notifications_count = 0
    user_role = None
    if request.user.is_authenticated:
        if hasattr(request.user, 'profile'):
            user_role = request.user.profile.role
        elif request.user.is_superuser:
            user_role = 'System Administrator'
            
        try:
            from reports.models import Notification
            unread_notifications_count = Notification.objects.filter(
                user=request.user,
                is_read=False
            ).count()
        except Exception:
            unread_notifications_count = 0

    return {
        'PORTAL_NAME': 'Public Healthcare Access & Quality Portal',
        'EMERGENCY_DISCLAIMER': (
            'For medical emergencies, contact official emergency services (Call 108 / 102). '
            'This portal does not provide emergency treatment.'
        ),
        'unread_notifications_count': unread_notifications_count,
        'current_user_role': user_role,
    }
