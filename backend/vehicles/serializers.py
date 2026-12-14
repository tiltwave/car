from decimal import Decimal

from django.conf import settings
from drf_spectacular.utils import OpenApiTypes, extend_schema_field
from rest_framework import serializers

from accounts.serializers import PublicProfileSerializer, StrictSerializer

from .models import Category, Condition, VehicleListing, VehiclePhoto, validate_model_year


class SuggestionRequestSerializer(StrictSerializer):
    category = serializers.ChoiceField(choices=Category.choices)
    condition = serializers.ChoiceField(choices=Condition.choices)
    model_year = serializers.IntegerField(validators=[validate_model_year])
    offers_without_driver = serializers.BooleanField(default=True)
    offers_with_driver = serializers.BooleanField(default=False)

    def validate(self, attrs):
        if not attrs.get("offers_without_driver", True) and not attrs.get(
            "offers_with_driver", False
        ):
            raise serializers.ValidationError("Offer at least one driver option.")
        return attrs


class SuggestionSerializer(serializers.Serializer):
    currency = serializers.CharField()
    age_band = serializers.CharField()
    price_without_driver = serializers.DecimalField(
        max_digits=10, decimal_places=2, allow_null=True
    )
    price_with_driver = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    rate_id = serializers.IntegerField(allow_null=True)
    note = serializers.CharField()


class ListingCreateSerializer(SuggestionRequestSerializer):
    make = serializers.CharField(max_length=80)
    model = serializers.CharField(max_length=80)
    seats = serializers.IntegerField(min_value=1, max_value=99)
    transmission = serializers.ChoiceField(choices=VehicleListing.Transmission.choices)
    fuel_type = serializers.ChoiceField(choices=VehicleListing.FuelType.choices)
    city = serializers.CharField(max_length=100)
    neighborhood = serializers.CharField(max_length=150)
    price_without_driver = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01"), allow_null=True, required=False
    )
    price_with_driver = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01"), allow_null=True, required=False
    )


class ListingUpdateSerializer(ListingCreateSerializer):
    revision = serializers.IntegerField(min_value=1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != "revision":
                field.required = False
                field.default = serializers.empty

    def validate(self, attrs):
        # Validate the complete merged listing in the service, under its row lock.
        return attrs


class RevisionSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)


class PhotoSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    def get_url(self, obj) -> str:
        return f"/api/v1/vehicles/{obj.listing_id}/photos/{obj.pk}/content/"

    class Meta:
        model = VehiclePhoto
        fields = ["id", "url", "width", "height", "byte_size", "is_cover"]
        read_only_fields = fields


class OwnerPhotoSerializer(PhotoSerializer):
    def get_url(self, obj) -> str:
        return f"/api/v1/vehicles/mine/{obj.listing_id}/photos/{obj.pk}/content/"


@extend_schema_field(OpenApiTypes.BINARY)
class PhotoFileField(serializers.FileField):
    pass


class PhotoUploadSerializer(RevisionSerializer):
    photo = PhotoFileField()


class PhotoPolicySerializer(serializers.Serializer):
    min_count = serializers.IntegerField()
    max_count = serializers.IntegerField()
    max_bytes = serializers.IntegerField()
    min_long_edge = serializers.IntegerField()
    min_short_edge = serializers.IntegerField()


def photo_policy():
    return {
        "min_count": settings.VEHICLE_PHOTO_MIN_COUNT,
        "max_count": settings.VEHICLE_PHOTO_MAX_COUNT,
        "max_bytes": settings.VEHICLE_PHOTO_MAX_BYTES,
        "min_long_edge": settings.VEHICLE_PHOTO_MIN_LONG_EDGE,
        "min_short_edge": settings.VEHICLE_PHOTO_MIN_SHORT_EDGE,
    }


class PublicListingSerializer(serializers.ModelSerializer):
    owner = PublicProfileSerializer(read_only=True)
    photos = PhotoSerializer(many=True, read_only=True)

    class Meta:
        model = VehicleListing
        fields = [
            "id",
            "owner",
            "make",
            "model",
            "model_year",
            "category",
            "condition",
            "seats",
            "transmission",
            "fuel_type",
            "city",
            "neighborhood",
            "offers_without_driver",
            "offers_with_driver",
            "price_without_driver",
            "price_with_driver",
            "currency",
            "photos",
        ]
        read_only_fields = fields


class PublicationInfoSerializer(serializers.Serializer):
    is_public = serializers.BooleanField()
    requirements = serializers.ListField(child=serializers.CharField())


class OwnerListingSerializer(PublicListingSerializer):
    photos = OwnerPhotoSerializer(many=True, read_only=True)
    required_photo_count = serializers.SerializerMethodField()
    publication = serializers.SerializerMethodField()

    @extend_schema_field(PublicationInfoSerializer)
    def get_publication(self, obj):
        # Visibility always uses the same queryset as public browsing, not a client rule.
        requirements = []
        if obj.status != VehicleListing.Status.APPROVED:
            requirements.append("Admin approval is required.")
        if obj.is_paused:
            requirements.append("Resume the listing after it is approved.")
        if obj.photos.count() < settings.VEHICLE_PHOTO_MIN_COUNT:
            requirements.append(f"At least {settings.VEHICLE_PHOTO_MIN_COUNT} photo(s) required.")
        for offered, price, label in (
            (obj.offers_without_driver, obj.price_without_driver, "without a driver"),
            (obj.offers_with_driver, obj.price_with_driver, "with a driver"),
        ):
            if offered and (price is None or price <= 0):
                requirements.append(f"A positive daily price {label} is required.")
        if not obj.owner.email_verified:
            requirements.append("Verify your email address.")
        if obj.owner.state != "active" or not obj.owner.user.is_active:
            requirements.append("An active owner account is required.")
        return {
            "is_public": VehicleListing.objects.public().filter(pk=obj.pk).exists(),
            "requirements": requirements,
        }

    def get_required_photo_count(self, obj) -> int:
        return settings.VEHICLE_PHOTO_MIN_COUNT

    class Meta(PublicListingSerializer.Meta):
        fields = [
            *PublicListingSerializer.Meta.fields,
            "status",
            "is_paused",
            "review_note",
            "revision",
            "created_at",
            "updated_at",
            "required_photo_count",
            "publication",
        ]
        read_only_fields = fields


class ChoiceSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()


class ListingOptionsSerializer(serializers.Serializer):
    photo_policy = PhotoPolicySerializer()
    categories = ChoiceSerializer(many=True)
    conditions = ChoiceSerializer(many=True)
    transmissions = ChoiceSerializer(many=True)
    fuel_types = ChoiceSerializer(many=True)
    currency = serializers.CharField()
    newer_max_age_years = serializers.IntegerField()
