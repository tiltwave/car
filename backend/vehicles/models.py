import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Count, Q
from django.utils import timezone


class Category(models.TextChoices):
    ECONOMY = "economy", "Economy"
    SEDAN = "sedan", "Sedan"
    SUV = "suv", "SUV"
    VAN = "van", "Van"


class Condition(models.TextChoices):
    EXCELLENT = "excellent", "Excellent"
    GOOD = "good", "Good / serviceable"


class AgeBand(models.TextChoices):
    NEWER = "newer", "10 years old or less"
    OLDER = "older", "More than 10 years old"


def validate_model_year(value):
    if value < 1886 or value > timezone.now().year + 1:
        raise ValidationError("Enter a model year between 1886 and next year.")


def age_band(model_year):
    return AgeBand.NEWER if timezone.now().year - model_year <= 10 else AgeBand.OLDER


def price_field(**kwargs):
    return models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        **kwargs,
    )


class VehicleListingQuerySet(models.QuerySet):
    def public(self):
        return (
            self.alias(_public_photo_count=Count("photos"))
            .filter(
                _public_photo_count__gte=settings.VEHICLE_PHOTO_MIN_COUNT,
                status="approved",
                is_paused=False,
                owner__state="active",
                owner__email_verified=True,
                owner__user__is_active=True,
            )
            .filter(
                Q(offers_without_driver=False) | Q(price_without_driver__gt=0),
                Q(offers_with_driver=False) | Q(price_with_driver__gt=0),
            )
        )


class VehicleListing(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending admin review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"

    class Transmission(models.TextChoices):
        MANUAL = "manual", "Manual"
        AUTOMATIC = "automatic", "Automatic"

    class FuelType(models.TextChoices):
        PETROL = "petrol", "Petrol"
        DIESEL = "diesel", "Diesel"
        HYBRID = "hybrid", "Hybrid"
        ELECTRIC = "electric", "Electric"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey("accounts.Account", on_delete=models.PROTECT, related_name="vehicles")
    make = models.CharField(max_length=80)
    model = models.CharField(max_length=80)
    model_year = models.PositiveSmallIntegerField(validators=[validate_model_year])
    category = models.CharField(max_length=12, choices=Category)
    condition = models.CharField(max_length=12, choices=Condition)
    seats = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(99)]
    )
    transmission = models.CharField(max_length=12, choices=Transmission)
    fuel_type = models.CharField(max_length=12, choices=FuelType)
    city = models.CharField(max_length=100)
    neighborhood = models.CharField(max_length=150)
    offers_without_driver = models.BooleanField(default=True)
    offers_with_driver = models.BooleanField(default=False)
    price_without_driver = price_field(null=True, blank=True)
    price_with_driver = price_field(null=True, blank=True)
    currency = models.CharField(max_length=3, default="ETB", editable=False)
    status = models.CharField(max_length=12, choices=Status, default=Status.DRAFT, editable=False)
    is_paused = models.BooleanField(default=False, editable=False)
    review_note = models.CharField(max_length=1000, blank=True, editable=False)
    revision = models.PositiveIntegerField(default=1, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = VehicleListingQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "id"]
        permissions = [("manage_listings", "Approve, reject, suspend and restore vehicle listings")]
        constraints = [
            models.CheckConstraint(condition=Q(currency="ETB"), name="vehicle_currency_etb"),
            models.CheckConstraint(
                condition=Q(offers_without_driver=True) | Q(offers_with_driver=True),
                name="vehicle_has_driver_option",
            ),
            models.CheckConstraint(
                condition=Q(price_without_driver__isnull=True) | Q(price_without_driver__gt=0),
                name="vehicle_positive_self_price",
            ),
            models.CheckConstraint(
                condition=Q(price_with_driver__isnull=True) | Q(price_with_driver__gt=0),
                name="vehicle_positive_driver_price",
            ),
            models.CheckConstraint(
                condition=Q(offers_without_driver=True) | Q(price_without_driver__isnull=True),
                name="vehicle_self_price_requires_option",
            ),
            models.CheckConstraint(
                condition=Q(offers_with_driver=True) | Q(price_with_driver__isnull=True),
                name="vehicle_driver_price_requires_option",
            ),
            models.CheckConstraint(
                condition=~Q(status="approved")
                | (
                    (Q(offers_without_driver=False) | Q(price_without_driver__isnull=False))
                    & (Q(offers_with_driver=False) | Q(price_with_driver__isnull=False))
                ),
                name="vehicle_approved_has_prices",
            ),
        ]

    def __str__(self):
        return f"{self.model_year} {self.make} {self.model}"

    def clean(self):
        errors = {}
        if not self.offers_without_driver and not self.offers_with_driver:
            errors["offers_with_driver"] = "Offer at least one driver option."
        for option in ("without_driver", "with_driver"):
            price = getattr(self, f"price_{option}")
            offered = getattr(self, f"offers_{option}")
            if not offered and price is not None:
                errors[f"price_{option}"] = "Clear the price for an unavailable option."
            if self.status == self.Status.APPROVED and offered and price is None:
                errors[f"price_{option}"] = "A price is required before approval."
        if errors:
            raise ValidationError(errors)


class PhotoObject(models.Model):
    """Durable upload/cleanup intent; object bytes never live in the database."""

    class State(models.TextChoices):
        PENDING = "pending", "Upload pending"
        LIVE = "live", "In use"
        DELETE = "delete", "Awaiting deletion"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    state = models.CharField(max_length=8, choices=State, default=State.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pk} ({self.state})"

    @property
    def key(self):
        return f"vehicle-photos/{self.pk}.jpg"


class VehiclePhoto(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    listing = models.ForeignKey(VehicleListing, on_delete=models.PROTECT, related_name="photos")
    stored_object = models.OneToOneField(PhotoObject, on_delete=models.PROTECT)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="vehicle_photos_uploaded"
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    byte_size = models.PositiveIntegerField()
    is_cover = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="vehicle_photos_reviewed",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-is_cover", "uploaded_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["listing"], condition=Q(is_cover=True), name="vehicle_one_cover_photo"
            ),
            models.CheckConstraint(
                condition=(
                    Q(reviewed_by__isnull=True, reviewed_at__isnull=True)
                    | Q(reviewed_by__isnull=False, reviewed_at__isnull=False)
                ),
                name="vehicle_photo_review_pair",
            ),
        ]

    def __str__(self):
        return f"Photo {self.pk}"


class AvailabilitySchedule(models.Model):
    class Mode(models.TextChoices):
        EVERY_DAY = "every_day", "Every day"
        WEEKENDS = "weekends", "Weekends only"
        SELECTED_DAYS = "selected_days", "Selected weekdays"

    listing = models.OneToOneField(
        VehicleListing, on_delete=models.CASCADE, primary_key=True, related_name="availability"
    )
    mode = models.CharField(max_length=16, choices=Mode, default=Mode.EVERY_DAY)
    weekday_mask = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(mode="selected_days", weekday_mask__gte=1, weekday_mask__lte=127)
                    | Q(mode__in=["every_day", "weekends"], weekday_mask=0)
                ),
                name="vehicle_availability_valid_schedule",
            )
        ]

    def __str__(self):
        return f"{self.listing_id}: {self.get_mode_display()}"


class AvailabilityDateBlock(models.Model):
    listing = models.ForeignKey(
        VehicleListing, on_delete=models.CASCADE, related_name="date_blocks"
    )
    date = models.DateField()

    class Meta:
        ordering = ["date"]
        constraints = [
            models.UniqueConstraint(fields=["listing", "date"], name="vehicle_block_unique_date")
        ]

    def __str__(self):
        return f"{self.listing_id}: {self.date}"


class AvailabilityPolicy(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    gap_hours = models.PositiveSmallIntegerField(default=12, validators=[MaxValueValidator(32767)])
    revision = models.PositiveIntegerField(default=1, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "global availability settings"
        verbose_name_plural = "global availability settings"
        constraints = [
            models.CheckConstraint(condition=Q(id=1), name="availability_policy_singleton")
        ]

    def __str__(self):
        return "Global availability settings"


class SuggestedRate(models.Model):
    category = models.CharField(max_length=12, choices=Category)
    age_band = models.CharField(max_length=8, choices=AgeBand)
    condition = models.CharField(max_length=12, choices=Condition)
    daily_rate = price_field(help_text="Suggested daily rate without driver, in ETB.")
    driver_allowance = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
        help_text="Extra daily ETB for a driver. Blank means no driver-inclusive suggestion.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "age_band", "condition"]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "age_band", "condition"], name="vehicle_suggested_rate_unique"
            ),
            models.CheckConstraint(condition=Q(daily_rate__gt=0), name="vehicle_rate_positive"),
            models.CheckConstraint(
                condition=Q(driver_allowance__isnull=True) | Q(driver_allowance__gte=0),
                name="vehicle_allowance_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.category} / {self.age_band} / {self.condition}"

    def clean(self):
        if self.daily_rate is not None and self.driver_allowance is not None:
            if self.daily_rate + self.driver_allowance > Decimal("99999999.99"):
                raise ValidationError(
                    {"driver_allowance": "Combined suggestion exceeds price limit."}
                )


class ListingEvent(models.Model):
    listing = models.ForeignKey(VehicleListing, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=40)
    revision = models.PositiveIntegerField()
    changes = models.JSONField(default=dict)
    note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.action} (revision {self.revision})"
