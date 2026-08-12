from .models import AuditLog


def log_action(
    *,
    user=None,
    parcel=None,
    action_type="STATUS_CHANGE",
    description="",
    request=None
):

    ip = None

    if request:
        ip = request.META.get("REMOTE_ADDR")

    AuditLog.objects.create(
        user=user,
        parcel=parcel,
        action_type=action_type,
        description=description,
        ip_address=ip
    )