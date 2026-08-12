from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (CustomUser,Station,Parcel,Notification,ParcelStatusHistory)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):

    model = CustomUser

    list_display = (
        "id",
        "phone_number",
        "account_type",
        "station",
        "is_staff",
        "is_active",
    )

    list_filter = (
        "account_type",
        "station",
        "is_staff",
        "is_active",
    )

    ordering = (
        "phone_number",
    )

    search_fields = (
        "phone_number",
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "phone_number",
                    "password",
                    "account_type",
                    "station",
                )
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (
            "Important Dates",
            {
                "fields": (
                    "last_login",
                    "date_joined",
                )
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "phone_number",
                    "password1",
                    "password2",
                    "account_type",
                    "station",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
    )

@admin.register(Station)
class StationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
        "city",
        "phone_number",
        "is_active",
    )

    search_fields = (
        "name",
        "city",
    )

    list_filter = (
        "is_active",
    )


@admin.register(Parcel)
class ParcelAdmin(admin.ModelAdmin):

    list_display = (
        "tracking_number",
        "sender",
        "receiver",
        "origin_station",
        "destination_station",
        "status",
        "created_at",
    )

    search_fields = (
        "tracking_number",
    )

    list_filter = (
        "status",
        "origin_station",
        "destination_station",
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "user",
        "title",
        "is_read",
        "created_at",
    )

    list_filter = (
        "is_read",
    )

    search_fields = (
        "title",
        "message",
    )


@admin.register(ParcelStatusHistory)
class ParcelStatusHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "parcel",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
    )

    search_fields = (
        "parcel__tracking_number",
    )