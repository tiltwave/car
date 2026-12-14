from django.urls import path

from .views import ReservationCancelView, ReservationDetailView, ReservationsView

urlpatterns = [
    path("", ReservationsView.as_view(), name="reservation-list"),
    path("<uuid:id>/", ReservationDetailView.as_view(), name="reservation-detail"),
    path("<uuid:id>/cancel/", ReservationCancelView.as_view(), name="reservation-cancel"),
]
