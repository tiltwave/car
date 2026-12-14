from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from accounts.views import AccountAPIView

from . import services
from .models import Reservation
from .serializers import (
    CancelSerializer,
    RequestSerializer,
    ReservationListSerializer,
    ReservationSerializer,
)


class ReservationPagination(PageNumberPagination):
    page_size = 25


class ReservationView(AccountAPIView):
    serializer_class = ReservationSerializer

    def visible(self, request):
        return Reservation.objects.filter(
            Q(renter_id=request.auth.account_id) | Q(listing__owner_id=request.auth.account_id)
        ).select_related("renter", "listing__owner")

    def output(self, request, row):
        return ReservationSerializer(row, context={"request": request}).data


class ReservationsView(ReservationView):
    @extend_schema(operation_id="reservations_list", responses=ReservationListSerializer)
    def get(self, request):
        paginator = ReservationPagination()
        rows = paginator.paginate_queryset(self.visible(request), request)
        return paginator.get_paginated_response([self.output(request, row) for row in rows])

    @extend_schema(request=RequestSerializer, responses={201: ReservationSerializer})
    def post(self, request):
        data = RequestSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.create(request.auth, data.validated_data)
        return Response(self.output(request, row), status=201)


class ReservationDetailView(ReservationView):
    def get(self, request, id):
        return Response(self.output(request, get_object_or_404(self.visible(request), id=id)))


class ReservationCancelView(ReservationView):
    @extend_schema(request=CancelSerializer, responses=ReservationSerializer)
    def post(self, request, id):
        data = CancelSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.cancel(request.auth, id, **data.validated_data)
        return Response(self.output(request, row))
