from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.models import Account
from accounts.serializers import MessageSerializer
from accounts.views import AccountAPIView

from . import services
from .models import Category, Condition, VehicleListing
from .serializers import (
    ListingCreateSerializer,
    ListingOptionsSerializer,
    ListingUpdateSerializer,
    OwnerListingSerializer,
    PublicListingSerializer,
    RevisionSerializer,
    SuggestionRequestSerializer,
    SuggestionSerializer,
    photo_policy,
)


class ListingPagination(PageNumberPagination):
    page_size = 20


class VehicleView(AccountAPIView):
    pagination_class = ListingPagination

    def listing_response(self, listing, status=200):
        return Response(OwnerListingSerializer(listing).data, status=status)

    def collection_response(self, queryset):
        page = self.paginate_queryset(
            queryset.select_related("owner__user").prefetch_related("photos")
        )
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class PublicVehicleView(VehicleView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = PublicListingSerializer


class PublicListingList(PublicVehicleView):
    @extend_schema(responses=PublicListingSerializer(many=True))
    def get(self, request):
        return self.collection_response(VehicleListing.objects.public())


class PublicListingDetail(PublicVehicleView):
    def get(self, request, listing_id):
        listing = get_object_or_404(
            VehicleListing.objects.public().select_related("owner"), pk=listing_id
        )
        return Response(self.get_serializer(listing).data)


class PublicOwnerListings(PublicVehicleView):
    @extend_schema(responses=PublicListingSerializer(many=True))
    def get(self, request, owner_id):
        owner = get_object_or_404(
            Account, pk=owner_id, state="active", email_verified=True, user__is_active=True
        )
        return self.collection_response(VehicleListing.objects.public().filter(owner=owner))


class OwnerListingList(VehicleView):
    serializer_class = OwnerListingSerializer

    def get_serializer_class(self):
        return ListingCreateSerializer if self.request.method == "POST" else OwnerListingSerializer

    @extend_schema(responses=OwnerListingSerializer(many=True))
    def get(self, request):
        return self.collection_response(
            VehicleListing.objects.filter(owner_id=request.auth.account_id)
        )

    @extend_schema(request=ListingCreateSerializer, responses={201: OwnerListingSerializer})
    def post(self, request):
        listing = services.create_listing(request.auth, self.validated(request))
        return self.listing_response(listing, status=201)


class OwnerListingDetail(VehicleView):
    serializer_class = OwnerListingSerializer

    def get_serializer_class(self):
        return ListingUpdateSerializer if self.request.method == "PATCH" else OwnerListingSerializer

    def get(self, request, listing_id):
        listing = get_object_or_404(
            VehicleListing.objects.select_related("owner"),
            pk=listing_id,
            owner_id=request.auth.account_id,
        )
        return self.listing_response(listing)

    @extend_schema(
        request=ListingUpdateSerializer,
        responses={200: OwnerListingSerializer, 409: MessageSerializer},
        description="Edit own listing using its current revision. Owner edits require reapproval.",
    )
    def patch(self, request, listing_id):
        data = self.validated(request)
        listing = services.edit_listing(request.auth, listing_id, data.pop("revision"), data)
        return self.listing_response(listing)


class OwnerListingAction(VehicleView):
    serializer_class = RevisionSerializer
    action = None

    @extend_schema(responses={200: OwnerListingSerializer, 409: MessageSerializer})
    def post(self, request, listing_id):
        data = self.validated(request)
        listing = services.owner_transition(request.auth, listing_id, data["revision"], self.action)
        return self.listing_response(listing)


class SuggestedPriceView(VehicleView):
    serializer_class = SuggestionRequestSerializer

    @extend_schema(responses=SuggestionSerializer)
    def post(self, request):
        result = services.suggested_prices(self.validated(request))
        return Response(SuggestionSerializer(result).data)


class ListingOptionsView(PublicVehicleView):
    serializer_class = ListingOptionsSerializer

    def get(self, request):
        def choices(enum):
            return [{"value": value, "label": label} for value, label in enum.choices]

        return Response(
            {
                "categories": choices(Category),
                "conditions": choices(Condition),
                "transmissions": choices(VehicleListing.Transmission),
                "fuel_types": choices(VehicleListing.FuelType),
                "currency": "ETB",
                "newer_max_age_years": 10,
                "photo_policy": photo_policy(),
            }
        )
