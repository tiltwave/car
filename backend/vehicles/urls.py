from django.urls import path

from . import availability_views, discovery_views, photo_views, views

urlpatterns = [
    path(
        "<uuid:listing_id>/rental-summary/",
        discovery_views.RentalSummaryView.as_view(),
        name="vehicle-rental-summary",
    ),
    path("search/", discovery_views.SearchView.as_view(), name="vehicle-search"),
    path(
        "search/options/",
        discovery_views.SearchOptionsView.as_view(),
        name="vehicle-search-options",
    ),
    path(
        "mine/<uuid:listing_id>/availability/",
        availability_views.OwnerAvailabilityView.as_view(),
        name="vehicle-availability",
    ),
    path(
        "mine/<uuid:listing_id>/availability/check/",
        availability_views.OwnerAvailabilityCheckView.as_view(),
        name="vehicle-availability-check",
    ),
    path(
        "mine/<uuid:listing_id>/photos/",
        photo_views.PhotoUploadView.as_view(),
        name="vehicle-photo-upload",
    ),
    path(
        "mine/<uuid:listing_id>/photos/<uuid:photo_id>/cover/",
        photo_views.PhotoActionView.as_view(action="cover"),
        name="vehicle-photo-cover",
    ),
    path(
        "mine/<uuid:listing_id>/photos/<uuid:photo_id>/delete/",
        photo_views.PhotoActionView.as_view(action="delete"),
        name="vehicle-photo-delete",
    ),
    path(
        "mine/<uuid:listing_id>/photos/<uuid:photo_id>/content/",
        photo_views.OwnerPhotoContent.as_view(),
        name="vehicle-photo-private",
    ),
    path(
        "<uuid:listing_id>/photos/<uuid:photo_id>/content/",
        photo_views.PublicPhotoContent.as_view(),
        name="vehicle-photo-public",
    ),
    path("", views.PublicListingList.as_view(), name="vehicle-list"),
    path("options/", views.ListingOptionsView.as_view(), name="vehicle-options"),
    path("suggested-prices/", views.SuggestedPriceView.as_view(), name="vehicle-suggested-prices"),
    path(
        "owners/<uuid:owner_id>/", views.PublicOwnerListings.as_view(), name="owner-public-vehicles"
    ),
    path("mine/", views.OwnerListingList.as_view(), name="owner-vehicle-list"),
    path(
        "mine/<uuid:listing_id>/", views.OwnerListingDetail.as_view(), name="owner-vehicle-detail"
    ),
    path(
        "mine/<uuid:listing_id>/submit/",
        views.OwnerListingAction.as_view(action="submit"),
        name="vehicle-submit",
    ),
    path(
        "mine/<uuid:listing_id>/pause/",
        views.OwnerListingAction.as_view(action="pause"),
        name="vehicle-pause",
    ),
    path(
        "mine/<uuid:listing_id>/resume/",
        views.OwnerListingAction.as_view(action="resume"),
        name="vehicle-resume",
    ),
    path("<uuid:listing_id>/", views.PublicListingDetail.as_view(), name="vehicle-detail"),
]
