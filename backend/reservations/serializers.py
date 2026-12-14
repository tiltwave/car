from datetime import timedelta

from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.serializers import StrictSerializer

from .models import CancellationReason, Reservation


class RequestSerializer(StrictSerializer):
    account_id = serializers.UUIDField(
        help_text="Account that reviewed the request; rejects an intervening account switch."
    )
    listing_id = serializers.UUIDField()
    request_key = serializers.UUIDField()
    pickup_date = serializers.DateField()
    pickup_time = serializers.TimeField(input_formats=["%H:%M"])
    return_date = serializers.DateField()
    with_driver = serializers.BooleanField()
    expected_total = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0)
    pickup_instructions = serializers.CharField(
        max_length=2000, allow_blank=True, required=False, default=""
    )
    return_instructions = serializers.CharField(
        max_length=2000, allow_blank=True, required=False, default=""
    )


class CancelSerializer(StrictSerializer):
    account_id = serializers.UUIDField()
    revision = serializers.IntegerField(min_value=1)
    reason_id = serializers.IntegerField(min_value=1)
    explanation = serializers.CharField(
        max_length=2000, required=False, allow_blank=True, default=""
    )


class ReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = CancellationReason
        fields = ["id", "text"]


class ReservationSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    can_cancel = serializers.SerializerMethodField()
    cancellation_reasons = serializers.SerializerMethodField()
    renter_name = serializers.CharField(source="renter.name")
    owner_name = serializers.CharField(source="listing.owner.name")

    class Meta:
        model = Reservation
        fields = [
            "id",
            "number",
            "listing_id",
            "car_name",
            "role",
            "renter_name",
            "owner_name",
            "pickup_at",
            "return_at",
            "days",
            "with_driver",
            "total",
            "status",
            "revision",
            "pickup_instructions",
            "return_instructions",
            "confirmed_at",
            "pickup_state",
            "actual_return_at",
            "return_verified_at",
            "canceled_at",
            "canceled_role",
            "cancellation_reason",
            "cancellation_explanation",
            "seen_at",
            "created_at",
            "can_cancel",
            "cancellation_reasons",
        ]
        read_only_fields = fields

    def get_role(self, row) -> str:
        return "renter" if row.renter_id == self.context["request"].auth.account_id else "owner"

    def get_can_cancel(self, row) -> bool:
        deadline = row.pickup_at - (
            timedelta(hours=3) if self.get_role(row) == "owner" else timedelta()
        )
        now = timezone.now()
        return (
            row.status in ("pending", "approved")
            and row.pickup_state != "collected"
            and now < row.pickup_at
            and now <= deadline
        )

    @extend_schema_field(ReasonSerializer(many=True))
    def get_cancellation_reasons(self, row):
        return ReasonSerializer(
            CancellationReason.objects.filter(active=True, **{self.get_role(row): True}), many=True
        ).data


class ReservationListSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    next = serializers.URLField(allow_null=True)
    previous = serializers.URLField(allow_null=True)
    results = ReservationSerializer(many=True)
