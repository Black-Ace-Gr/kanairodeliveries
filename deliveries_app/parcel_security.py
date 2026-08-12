from django.utils import timezone
from datetime import timedelta


MAX_ATTEMPTS = 5
LOCK_MINUTES = 10


def is_parcel_locked(parcel):

    if parcel.verification_locked_until:

        if timezone.now() < parcel.verification_locked_until:
            return True

        # auto reset after lock expires
        parcel.verification_attempts = 0
        parcel.verification_locked_until = None
        parcel.save()

    return False


def register_failed_parcel_attempt(parcel):

    parcel.verification_attempts += 1

    if parcel.verification_attempts >= MAX_ATTEMPTS:

        parcel.verification_locked_until = timezone.now() + timedelta(
            minutes=LOCK_MINUTES
        )

    parcel.save()


def reset_parcel_attempts(parcel):

    parcel.verification_attempts = 0
    parcel.verification_locked_until = None
    parcel.save()