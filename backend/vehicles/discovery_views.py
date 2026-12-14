from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from . import discovery
from .models import Neighborhood, VehicleListing
from .views import ListingOptionsView, PublicVehicleView


class SearchOptionsView(ListingOptionsView):
    serializer_class = discovery.SearchOptionsSerializer

    def get(self, request):
        result = super().get(request).data
        query = discovery.SearchQuerySerializer(data={})
        query.is_valid(raise_exception=True)
        result.update(
            neighborhoods=Neighborhood.objects.filter(is_active=True, zone__is_active=True),
            defaults=discovery.resolved(query.validated_data),
        )
        response = Response(self.get_serializer(result).data)
        response["Cache-Control"] = "no-store"
        return response


class SearchView(PublicVehicleView):
    serializer_class = discovery.SearchResultSerializer
    pagination_class = None

    @extend_schema(
        parameters=[discovery.SearchQuerySerializer], responses=discovery.SearchResultSerializer
    )
    def get(self, request):
        query = discovery.SearchQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        response = Response(self.get_serializer(discovery.search(query.validated_data)).data)
        response["Cache-Control"] = "no-store"
        return response


class RentalSummaryView(PublicVehicleView):
    serializer_class = discovery.RentalSummarySerializer
    pagination_class = None

    @extend_schema(
        parameters=[discovery.RentalQuerySerializer], responses=discovery.RentalSummarySerializer
    )
    def get(self, request, listing_id):
        car = get_object_or_404(
            VehicleListing.objects.public()
            .select_related("availability")
            .prefetch_related("date_blocks"),
            pk=listing_id,
        )
        query = discovery.RentalQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        response = Response(
            self.get_serializer(discovery.rental_summary(car, query.validated_data)).data
        )
        response["Cache-Control"] = "no-store"
        return response
