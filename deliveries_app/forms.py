from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .parcel_security import (
    is_parcel_locked,
    register_failed_parcel_attempt,
    reset_parcel_attempts
)
from .models import CustomUser, Parcel
from .utils import normalize_phone_number
from .login_security import (
    is_account_locked,
    register_failed_login,
    reset_login_attempts
)

# =========================
# PARCEL VERIFICATION FORM
# =========================

class ParcelVerificationForm(forms.Form):

    tracking_number = forms.CharField(max_length=20)
    verification_code = forms.CharField(max_length=6)

    def clean(self):

        cleaned_data = super().clean()

        tracking_number = cleaned_data.get("tracking_number")
        verification_code = cleaned_data.get("verification_code")

        try:
            parcel = Parcel.objects.get(
                tracking_number=tracking_number
            )

        except Parcel.DoesNotExist:
            raise forms.ValidationError("Parcel not found.")

        # 1. Check if parcel is locked
        if is_parcel_locked(parcel):
            raise forms.ValidationError(
                "Too many incorrect attempts. Try again later."
            )

        # 2. Prevent reuse after delivery
        if parcel.status == Parcel.DELIVERED:
            raise forms.ValidationError(
                "This parcel has already been collected."
            )

        # 3. Wrong code handling (IMPORTANT PART)
        if str(parcel.verification_code).strip() != str(verification_code).strip():
            register_failed_parcel_attempt(parcel)

            raise forms.ValidationError(
                "Invalid verification code."
            )

        # 4. Success → reset attempts
        reset_parcel_attempts(parcel)

        self.parcel = parcel
        return cleaned_data

# =========================
# PARCEL CREATION FORM
# =========================

class ParcelCreateForm(forms.ModelForm):

    receiver_phone = forms.CharField(label="Receiver Phone Number")

    class Meta:
        model = Parcel
        fields = (
            "receiver_phone",
            "origin_station",
            "destination_station",
            "description",
            "weight",
            "declared_value",
        )

        widgets = {
            "description": forms.Textarea(attrs={"rows": 4})
        }

    def clean_receiver_phone(self):

        phone_number = self.cleaned_data["receiver_phone"]

        phone_number = normalize_phone_number(phone_number)

        try:
            CustomUser.objects.get(phone_number=phone_number)

        except CustomUser.DoesNotExist:
            raise forms.ValidationError(
                "Receiver account not found."
            )

        return phone_number


# =========================
# REGISTRATION FORM
# =========================

class RegistrationForm(forms.ModelForm):

    password1 = forms.CharField(widget=forms.PasswordInput())
    password2 = forms.CharField(widget=forms.PasswordInput())

    class Meta:
        model = CustomUser
        fields = ("phone_number",)

    def clean_phone_number(self):

        phone_number = self.cleaned_data["phone_number"]

        phone_number = normalize_phone_number(phone_number)

        return phone_number

    def clean_password1(self):

        password1 = self.cleaned_data.get("password1")

        try:
            validate_password(password1)

        except ValidationError as e:
            raise forms.ValidationError(e.messages)

        return password1

    def clean(self):

        cleaned_data = super().clean()

        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords do not match.")

        return cleaned_data

    def save(self, commit=True):

        user = CustomUser.objects.create_user(
            phone_number=self.cleaned_data["phone_number"],
            password=self.cleaned_data["password1"]
        )

        return user


# =========================
# LOGIN FORM (SECURED)
# =========================

class LoginForm(forms.Form):

    phone_number = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput())

    def clean(self):

        cleaned_data = super().clean()

        raw_phone = cleaned_data.get("phone_number")
        password = cleaned_data.get("password")

        # Normalize phone number
        try:
            phone_number = normalize_phone_number(raw_phone)

        except Exception:
            raise forms.ValidationError(
                "Invalid phone number format."
            )

        # Authenticate user
        user = authenticate(
            phone_number=phone_number,
            password=password
        )

        # Handle failed login tracking
        if not user:

            try:
                user_obj = CustomUser.objects.get(
                    phone_number=phone_number
                )
                register_failed_login(user_obj)

            except CustomUser.DoesNotExist:
                pass

            raise forms.ValidationError(
                "Invalid phone number or password."
            )

        # Check account lock
        if is_account_locked(user):

            raise forms.ValidationError(
                "Account temporarily locked due to too many failed attempts."
            )

        reset_login_attempts(user)

        self.user = user
        return cleaned_data

    def get_user(self):
        return self.user