from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response

from accounts.serializers import MessageSerializer, StrictSerializer
from accounts.views import AccountAPIView

from . import availability, services
from .models import AvailabilitySchedule, VehicleListing


class AvailabilityUpdateSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)
    mode = serializers.ChoiceField(choices=AvailabilitySchedule.Mode.choices)
    weekdays = serializers.ListField(
        child=serializers.IntegerField(min_value=0, max_value=6), max_length=7
    )
    blocked_dates = serializers.ListField(
        child=serializers.DateField(), max_length=availability.MAX_DATES
    )


class OwnerAvailabilitySerializer(AvailabilityUpdateSerializer):
    timezone = serializers.CharField()
    gap_hours = serializers.IntegerField()
    reservation_checks_integrated = serializers.BooleanField()


class AwareDateTimeField(serializers.DateTimeField):
    def enforce_timezone(self, value):
        if timezone.is_naive(value):
            self.fail("invalid", format="ISO 8601 including offset, e.g. +03:00")
        return super().enforce_timezone(value)


class AvailabilityCheckSerializer(StrictSerializer):
    pickup_at = AwareDateTimeField(default_timezone=availability.ETHIOPIA)
    days = serializers.IntegerField(min_value=1, max_value=availability.MAX_RENTAL_DAYS)
    with_driver = serializers.BooleanField()


class AvailabilityMessageSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()


class AvailabilityResultSerializer(serializers.Serializer):
    available = serializers.BooleanField()
    pickup_at = serializers.DateTimeField(default_timezone=availability.ETHIOPIA)
    return_at = serializers.DateTimeField(default_timezone=availability.ETHIOPIA)
    gap_ends_at = serializers.DateTimeField(default_timezone=availability.ETHIOPIA)
    gap_hours = serializers.IntegerField()
    days = serializers.IntegerField()
    timezone = serializers.CharField()
    reasons = AvailabilityMessageSerializer(many=True)
    warnings = AvailabilityMessageSerializer(many=True)
    reservation_checks_integrated = serializers.BooleanField()


class OwnerAvailabilityView(AccountAPIView):
    serializer_class = AvailabilityUpdateSerializer

    @extend_schema(responses=OwnerAvailabilitySerializer)
    @transaction.atomic
    def get(self, request, listing_id):
        # Same lock order as all owner writes: consistent revision plus schedule snapshot.
        services.lock_owner(request.auth.account_id, request.auth)
        listing = get_object_or_404(
            VehicleListing.objects.select_for_update(),
            pk=listing_id,
            owner_id=request.auth.account_id,
        )
        return Response(OwnerAvailabilitySerializer(availability.owner_data(listing)).data)

    @extend_schema(
        request=AvailabilityUpdateSerializer,
        responses={200: OwnerAvailabilitySerializer, 409: MessageSerializer},
        description=(
            "Replace the complete owner schedule and date-block set using its loaded "
            "revision. This does not request listing reapproval."
        ),
    )
    @transaction.atomic
    def put(self, request, listing_id):
        # Replace a complete snapshot: revision and all fields are required.
        listing = availability.save_schedule(request.auth, listing_id, **self.validated(request))
        return Response(OwnerAvailabilitySerializer(availability.owner_data(listing)).data)


class OwnerAvailabilityCheckView(AccountAPIView):
    serializer_class = AvailabilityCheckSerializer

    @extend_schema(
        responses=AvailabilityResultSerializer,
        description=(
            "Read-only owner preview. Does not reserve dates. Real reservation/return "
            "integrations are not yet implemented; reservation_checks_integrated is false."
        ),
    )
    @transaction.atomic
    def post(self, request, listing_id):
        data = self.validated(request)
        services.lock_owner(request.auth.account_id, request.auth)
        listing = get_object_or_404(
            VehicleListing.objects.select_for_update(),
            pk=listing_id,
            owner_id=request.auth.account_id,
        )
        return Response(
            AvailabilityResultSerializer(availability.check_listing(listing, **data)).data
        )
