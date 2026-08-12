from django.shortcuts import (render,redirect,get_object_or_404)
from django.db import models
from django.contrib.auth import (login,logout)
from django.contrib.auth.decorators import (login_required)
from django.contrib import messages
from .models import (CustomUser,Parcel,Notification,ParcelStatusHistory)
from .forms import (RegistrationForm,LoginForm,ParcelCreateForm,ParcelVerificationForm)
from .decorators import staff_required
from .audit import log_action

def register_view(request):
    if request.method == "POST":
        form = RegistrationForm(
            request.POST
        )
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Account created successfully."
            )
            return redirect("login")
    else:
        form = RegistrationForm()
    return render(request,"deliveries_app/register.html",{"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect(
            "dashboard"
        )
    if request.method == "POST":
        form = LoginForm(
            request.POST
        )
        if form.is_valid():
            login(
                request,
                form.get_user()
            )
            return redirect("dashboard")
    else:
        form = LoginForm()
    return render(request,"deliveries_app/login.html",{"form": form})


@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def dashboard_view(request):
    sent_count = Parcel.objects.filter(sender=request.user).count()
    received_count = Parcel.objects.filter(receiver=request.user).count()
    unread_notifications = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()
    context = {
        "sent_count": sent_count,
        "received_count": received_count,
        "unread_notifications": unread_notifications,
    }
    return render(request,"deliveries_app/dashboard.html",context)


@login_required
def create_parcel_view(request):
    if request.method == "POST":
        form = ParcelCreateForm(request.POST)
        if form.is_valid():
            receiver_phone = form.cleaned_data[
                "receiver_phone"
            ]
            receiver = CustomUser.objects.get(
                phone_number=receiver_phone
            )
            parcel = form.save(commit=False)
            parcel.sender = request.user
            parcel.receiver = receiver
            parcel.save()
            ParcelStatusHistory.objects.create(
                parcel=parcel,
                status=parcel.status,
                note="Parcel created."
            )
            Notification.objects.create(
                user=request.user,
                title="Parcel Created",
                message=(
                    f"Tracking Number: "
                    f"{parcel.tracking_number}"
                )
            )
            Notification.objects.create(
                user=receiver,
                title="Incoming Parcel",
                message=(
                    f"You have a parcel "
                    f"coming your way. "
                    f"Tracking Number: "
                    f"{parcel.tracking_number}"
                )
            )
            messages.success(
                request,
                "Parcel created successfully."
            )
            return redirect(
                "parcel_detail",
                tracking_number=parcel.tracking_number
            )
    else:
        form = ParcelCreateForm()
    return render(request,"deliveries_app/create_parcel.html",
        {"form": form}
    )


@login_required
def my_parcels_view(request):
    sent_parcels = Parcel.objects.filter(
        sender=request.user
    ).order_by( "-created_at")
    received_parcels = Parcel.objects.filter(
        receiver=request.user
    ).order_by("-created_at")
    context = {
        "sent_parcels": sent_parcels,
        "received_parcels": received_parcels,
    }
    return render(request, "deliveries_app/my_parcels.html",context
    )
@login_required
def parcel_detail_view(
    request,
    tracking_number
):
    parcel = get_object_or_404(
        Parcel.objects.filter(
            tracking_number=tracking_number
        ).filter(
            models.Q(sender=request.user) |
            models.Q(receiver=request.user)
        )
    )

    history = parcel.history.all().order_by(
        "created_at"
    )

    context = {
        "parcel": parcel,
        "history": history,
    }

    return render(
        request,
        "deliveries_app/parcel_detail.html",
        context
    )


@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by(
        "-created_at"
    )
    notifications.update(
        is_read=True
    )
    return render(
        request,
        "deliveries_app/notifications.html",
        {
            "notifications": notifications
        }
    )
@login_required
@staff_required
def station_dashboard_view(request):

    VALID_TRANSITIONS = {
        Parcel.CREATED: [
            Parcel.RECEIVED_AT_ORIGIN
        ],
        Parcel.RECEIVED_AT_ORIGIN: [
            Parcel.IN_TRANSIT
        ],
        Parcel.IN_TRANSIT: [
            Parcel.ARRIVED_AT_DESTINATION
        ],
        Parcel.ARRIVED_AT_DESTINATION: [
            Parcel.READY_FOR_COLLECTION
        ],
        Parcel.READY_FOR_COLLECTION: [],
    }

    if request.method == "POST":

        parcel_id = request.POST.get(
            "parcel_id"
        )

        status = request.POST.get(
            "status"
        )

        parcel = get_object_or_404(
            Parcel,
            id=parcel_id
        )
        if (
                parcel.destination_station
                != request.user.station
        ):
            messages.error(
                request,
                "You are not authorized to update this parcel."
            )

            return redirect(
                "station_dashboard"
            )

        if status not in VALID_TRANSITIONS.get(
            parcel.status,
            []
        ):

            messages.error(
                request,
                "Invalid status transition."
            )

            return redirect(
                "station_dashboard"
            )

        parcel.status = status
        parcel.save()
        log_action(
            user=request.user,
            parcel=parcel,
            action_type="STATUS_CHANGE",
            description=(
                f"{request.user.phone_number} changed status "
                f"to {status}"
            ),
            request=request
        )
        ParcelStatusHistory.objects.create(
            parcel=parcel,
            status=status,
            note=f"Status updated to {status}"
        )

        Notification.objects.create(
            user=parcel.sender,
            title="Parcel Update",
            message=f"Your parcel is now: {status}"
        )

        Notification.objects.create(
            user=parcel.receiver,
            title="Parcel Update",
            message=f"Your parcel is now: {status}"
        )

        messages.success(
            request,
            "Parcel status updated."
        )

        return redirect(
            "station_dashboard"
        )

    parcels = Parcel.objects.filter(
        destination_station=request.user.station
    ).exclude(
        status=Parcel.DELIVERED
    ).order_by(
        "-created_at"
    )

    return render(
        request,
        "deliveries_app/station_dashboard.html",
        {
            "parcels": parcels
        }
    )
@login_required
@staff_required
def verify_collection_view(request):

    if request.method == "POST":

        form = ParcelVerificationForm(
            request.POST
        )

        if form.is_valid():

            try:

                parcel = form.get_parcel()

            except Parcel.DoesNotExist:

                messages.error(
                    request,
                    "Parcel not found."
                )

                return redirect(
                    "verify_collection"
                )

            if (
                parcel.destination_station
                != request.user.station
            ):

                messages.error(
                    request,
                    "You are not authorized to release this parcel."
                )

                return redirect(
                    "station_dashboard"
                )

            if parcel.status == Parcel.DELIVERED:

                messages.error(
                    request,
                    "Parcel already delivered."
                )

                return redirect(
                    "station_dashboard"
                )

            if (
                parcel.status
                != Parcel.READY_FOR_COLLECTION
            ):
                messages.error(
                    request,
                    "Parcel is not ready for collection."
                )
                return redirect(
                    "verify_collection"
                )
            parcel.status = Parcel.DELIVERED
            parcel.save()
            log_action(
                user=request.user,
                parcel=parcel,
                action_type="PARCEL_VERIFICATION",
                description=(
                    f"Parcel {parcel.tracking_number} "
                    f"delivered by {request.user.phone_number}"
                ),
                request=request
            )
            ParcelStatusHistory.objects.create(
                parcel=parcel,
                status=Parcel.DELIVERED,
                note=(
                    f"Parcel collected and released by "
                    f"{request.user.phone_number}"
                )
            )

            Notification.objects.create(
                user=parcel.sender,
                title="Parcel Delivered",
                message=(
                    f"Parcel {parcel.tracking_number} "
                    f"has been delivered successfully."
                )
            )

            Notification.objects.create(
                user=parcel.receiver,
                title="Parcel Collected",
                message=(
                    f"Parcel {parcel.tracking_number} "
                    f"has been collected successfully."
                )
            )

            messages.success(
                request,
                "Parcel released successfully."
            )

            return redirect(
                "station_dashboard"
            )

    else:

        form = ParcelVerificationForm()

    return render(
        request,
        "deliveries_app/verify_collection.html",
        {
            "form": form
        }
    )