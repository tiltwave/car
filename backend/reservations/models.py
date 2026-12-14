import uuid
from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class ReservationSettings(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    email_enabled = models.BooleanField(
        "Send reservation emails globally",
        default=True,
        help_text=(
            "Recommended: keep enabled. Turning this off stops all reservation emails for "
            "everyone, including retries. It does not disable account verification/sign-in emails."
        ),
    )
    pickup_grace_hours = models.PositiveSmallIntegerField(
        default=1, validators=[MaxValueValidator(168)]
    )
    return_grace_hours = models.PositiveSmallIntegerField(
        default=6,
        validators=[MaxValueValidator(168)],
        help_text="Internal guidance only; no automatic charges. Applies to open reservations.",
    )
    email_approved = models.BooleanField("Email renter after approval", default=True)
    email_updated = models.BooleanField("Email renter after date or price changes", default=True)
    email_renter_cancellation = models.BooleanField(
        "Email admins when renter cancels", default=True
    )
    email_owner_cancellation = models.BooleanField("Email admins when owner cancels", default=True)
    email_admin_cancellation = models.BooleanField("Email admins when admin cancels", default=True)

    class Meta:
        verbose_name = "Reservation settings"
        verbose_name_plural = "Reservation settings"
        constraints = [
            models.CheckConstraint(condition=models.Q(id=1), name="reservation_settings_singleton")
        ]

    def __str__(self):
        return "Global reservation settings"


class CancellationReason(models.Model):
    text = models.CharField(max_length=160)
    active = models.BooleanField(default=True)
    renter = models.BooleanField(default=True)
    owner = models.BooleanField(default=True)
    admin = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.text


class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending admin approval"
        APPROVED = "approved", "Approved"
        DECLINED = "declined", "Declined"
        CANCELED = "canceled", "Canceled"
        COMPLETED = "completed", "Completed"

    class Pickup(models.TextChoices):
        UNKNOWN = "unknown", "Not verified"
        COLLECTED = "collected", "Collected"
        NOT_COLLECTED = "not_collected", "Not picked up"

    number = models.BigAutoField(primary_key=True)
    id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    listing = models.ForeignKey(
        "vehicles.VehicleListing", on_delete=models.PROTECT, related_name="reservations"
    )
    renter = models.ForeignKey(
        "accounts.Account", on_delete=models.PROTECT, related_name="reservations"
    )
    request_key = models.UUIDField()
    request_fingerprint = models.CharField(max_length=64)
    car_name = models.CharField(max_length=200)
    pickup_at = models.DateTimeField()
    return_at = models.DateTimeField()
    days = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(366)]
    )
    with_driver = models.BooleanField()
    gap_hours = models.PositiveSmallIntegerField()
    original_total = models.DecimalField(max_digits=14, decimal_places=2)
    total = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    pickup_instructions = models.TextField(blank=True, max_length=2000)
    return_instructions = models.TextField(blank=True, max_length=2000)
    status = models.CharField(max_length=12, choices=Status, default=Status.PENDING)
    revision = models.PositiveIntegerField(default=1)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    pickup_state = models.CharField(max_length=16, choices=Pickup, default=Pickup.UNKNOWN)
    pickup_verified_at = models.DateTimeField(null=True, blank=True)
    actual_pickup_at = models.DateTimeField(null=True, blank=True)
    actual_return_at = models.DateTimeField(null=True, blank=True)
    return_verified_at = models.DateTimeField(null=True, blank=True)
    return_outstanding = models.BooleanField(
        default=False, help_text="Canceled rental still requiring physical return verification."
    )
    canceled_at = models.DateTimeField(null=True, blank=True)
    canceled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reservation_cancellations",
    )
    canceled_role = models.CharField(max_length=8, blank=True)
    cancellation_reason = models.CharField(max_length=160, blank=True)
    cancellation_explanation = models.TextField(blank=True, max_length=2000)
    seen_at = models.DateTimeField(null=True, blank=True)
    seen_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="seen_cancellations",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-number"]
        permissions = [("manage_reservations", "Manage reservations and handover queues")]
        constraints = [
            models.UniqueConstraint(
                fields=["renter", "request_key"], name="reservation_request_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(return_at__gt=models.F("pickup_at")),
                name="reservation_times_ordered",
            ),
            models.CheckConstraint(
                condition=models.Q(total__gte=0), name="reservation_total_nonnegative"
            ),
        ]
        indexes = [models.Index(fields=["listing", "status", "return_at"])]

    def __str__(self):
        return f"Reservation #{self.number} — {self.car_name}"

    @property
    def blocks_car(self):
        return self.return_verified_at is None and (
            self.return_outstanding
            or (self.status == self.Status.APPROVED and self.return_at <= timezone.now())
        )

    @property
    def gap_ends_at(self):
        return (self.actual_return_at or self.return_at) + timedelta(hours=self.gap_hours)


class ReservationEvent(models.Model):
    reservation = models.ForeignKey(Reservation, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=32)
    changes = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"Reservation #{self.reservation_id}: {self.action}"


class ReservationEmail(models.Model):
    event = models.ForeignKey(ReservationEvent, on_delete=models.PROTECT)
    recipient = models.EmailField()
    subject = models.CharField(max_length=200)
    body = models.TextField()
    state = models.CharField(
        max_length=10,
        choices=[("pending", "Pending"), ("sent", "Sent"), ("failed", "Failed")],
        default="pending",
    )
    attempts = models.PositiveIntegerField(default=0)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "recipient"], name="reservation_email_event_recipient"
            )
        ]

    def __str__(self):
        return f"{self.subject} ({self.state})"
