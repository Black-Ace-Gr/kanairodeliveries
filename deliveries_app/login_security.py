from django.utils import timezone
from datetime import timedelta
from .audit import log_action

MAX_ATTEMPTS = 5
LOCK_TIME_MINUTES = 15


def is_account_locked(user):

    if user.account_locked_until:

        if timezone.now() < user.account_locked_until:
            return True

        # unlock after time expires
        user.failed_login_attempts = 0
        user.account_locked_until = None
        user.save(update_fields=[
            "failed_login_attempts",
            "account_locked_until"
        ])

    return False


def register_failed_login(user, request=None):

    user.failed_login_attempts += 1

    # lock account if threshold exceeded
    if user.failed_login_attempts >= MAX_ATTEMPTS:

        user.account_locked_until = timezone.now() + timedelta(
            minutes=LOCK_TIME_MINUTES
        )

    user.save(update_fields=[
        "failed_login_attempts",
        "account_locked_until"
    ])

    # audit log
    log_action(
        user=user,
        action_type="FAILED_LOGIN",
        description=(
            f"Failed login attempt #{user.failed_login_attempts}"
        ),
        request=request
    )


def reset_login_attempts(user):

    user.failed_login_attempts = 0
    user.account_locked_until = None

    user.save(update_fields=[
        "failed_login_attempts",
        "account_locked_until"
    ])

    # audit log (successful login reset)
    log_action(
        user=user,
        action_type="LOGIN",
        description="Successful login - reset failed attempts"
    )