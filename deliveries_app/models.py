from django.db import models
from django.contrib.auth.models import AbstractUser
from .managers import CustomUserManager
import random
import string


class CustomUser(AbstractUser):
    CUSTOMER = "CUSTOMER"
    STAFF = "STAFF"
    ADMIN = "ADMIN"
    ACCOUNT_TYPES = [
        (CUSTOMER, "Customer"),
        (STAFF, "Station Staff"),
        (ADMIN, "Admin"),
    ]
    failed_login_attempts = models.PositiveIntegerField(default=0)
    account_locked_until = models.DateTimeField(null=True, blank=True)
    station = models.ForeignKey(
        "Station",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_members"
    )
    username = None
    phone_number = models.CharField(
        max_length=15,
        unique=True
    )
    account_type = models.CharField(
        max_length=20,
        choices=ACCOUNT_TYPES,
        default=CUSTOMER
    )
    objects = CustomUserManager()
    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.phone_number


class Station(models.Model):

    name = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    address = models.TextField()
    phone_number = models.CharField(max_length=15)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "city"],
                name="unique_station_per_city"
            )
        ]

    def __str__(self):
        return f"{self.name} - ({self.city})"


class Parcel(models.Model):

    CREATED = "CREATED"
    RECEIVED_AT_ORIGIN = "RECEIVED_AT_ORIGIN"
    IN_TRANSIT = "IN_TRANSIT"
    ARRIVED_AT_DESTINATION = "ARRIVED_AT_DESTINATION"
    READY_FOR_COLLECTION = "READY_FOR_COLLECTION"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (CREATED, "Created"),
        (RECEIVED_AT_ORIGIN, "Received At Origin"),
        (IN_TRANSIT, "In Transit"),
        (ARRIVED_AT_DESTINATION, "Arrived At Destination"),
        (READY_FOR_COLLECTION, "Ready For Collection"),
        (DELIVERED, "Delivered"),
        (CANCELLED, "Cancelled"),
    ]
    verification_attempts = models.PositiveIntegerField(default=0)
    verification_locked_until = models.DateTimeField(null=True, blank=True)
    sender = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name="sent_parcels")
    receiver = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name="received_parcels")
    origin_station = models.ForeignKey(Station,on_delete=models.CASCADE,related_name="origin_parcels")
    destination_station = models.ForeignKey(Station,on_delete=models.CASCADE,related_name="destination_parcels")
    tracking_number = models.CharField(max_length=20,unique=True,blank=True)
    verification_code = models.CharField(max_length=6,blank=True)
    description = models.TextField()
    weight = models.DecimalField(max_digits=10,decimal_places=2)
    declared_value = models.DecimalField(max_digits=12,decimal_places=2,default=0)
    status = models.CharField(max_length=50,choices=STATUS_CHOICES,default=CREATED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def save(self, *args, **kwargs):
        if not self.tracking_number:
            self.tracking_number = (
                "DLV-" +
                ''.join(
                    random.choices(
                        string.digits,
                        k=8
                    )
                )
            )
        if not self.verification_code:
            self.verification_code = ''.join(
                random.choices(
                    string.digits,
                    k=4
                )
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return self.tracking_number


class Notification(models.Model):
    user = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name="notifications")
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class ParcelStatusHistory(models.Model):
    parcel = models.ForeignKey(Parcel,on_delete=models.CASCADE,related_name="history")
    status = models.CharField(max_length=50)
    note = models.TextField(blank=True,null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (f"{self.parcel.tracking_number}"f" - {self.status}")

class AuditLog(models.Model):

    ACTION_TYPES = [
        ("STATUS_CHANGE", "Status Change"),
        ("LOGIN", "Login"),
        ("FAILED_LOGIN", "Failed Login"),
        ("PARCEL_VERIFICATION", "Parcel Verification"),
    ]

    user = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    parcel = models.ForeignKey(
        Parcel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    action_type = models.CharField(
        max_length=30,
        choices=ACTION_TYPES
    )

    description = models.TextField()

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.action_type} - {self.created_at}"