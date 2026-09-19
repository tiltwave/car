from django.conf import settings
from django.core.files.uploadhandler import FileUploadHandler, StopUpload
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser

from . import photo_services, photo_storage
from .models import VehicleListing, VehiclePhoto
from .serializers import OwnerListingSerializer, PhotoUploadSerializer, RevisionSerializer
from .views import PublicVehicleView, VehicleView


class PhotoSizeLimit(FileUploadHandler):
    def __init__(self, request):
        super().__init__(request)
        self.total = 0
        self.exceeded = False

    def receive_data_chunk(self, raw_data, start):
        self.total += len(raw_data)
        if self.total > settings.VEHICLE_PHOTO_MAX_BYTES:
            self.exceeded = True
            raise StopUpload(connection_reset=False)
        return raw_data

    def file_complete(self, file_size):
        return None


class PhotoUploadView(VehicleView):
    serializer_class = PhotoUploadSerializer
    parser_classes = [MultiPartParser]

    def initialize_request(self, request, *args, **kwargs):
        self.size_limit = PhotoSizeLimit(request)
        request.upload_handlers.insert(0, self.size_limit)
        return super().initialize_request(request, *args, **kwargs)

    @extend_schema(responses={201: OwnerListingSerializer})
    def post(self, request, listing_id):
        payload = request.data
        if self.size_limit.exceeded:
            raise ValidationError({"photo": "Choose a photo no larger than 10 MB."})
        serializer = self.get_serializer(data=payload)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        listing = photo_services.upload_photo(
            request.auth, listing_id, data["revision"], data["photo"]
        )
        return self.listing_response(listing, status=201)


class PhotoActionView(VehicleView):
    serializer_class = RevisionSerializer
    action = None

    @extend_schema(responses=OwnerListingSerializer)
    def post(self, request, listing_id, photo_id):
        data = self.validated(request)
        listing = photo_services.owner_action(
            request.auth, listing_id, photo_id, data["revision"], self.action
        )
        return self.listing_response(listing)


def photo_response(photo):
    response = HttpResponse(photo_storage.read(photo.stored_object), content_type="image/jpeg")
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


class OwnerPhotoContent(VehicleView):
    @extend_schema(responses={(200, "image/jpeg"): bytes})
    def get(self, request, listing_id, photo_id):
        photo = get_object_or_404(
            VehiclePhoto.objects.select_related("stored_object"),
            pk=photo_id,
            listing_id=listing_id,
            listing__owner_id=request.auth.account_id,
        )
        return photo_response(photo)


class PublicPhotoContent(PublicVehicleView):
    @extend_schema(responses={(200, "image/jpeg"): bytes})
    def get(self, request, listing_id, photo_id):
        listing = get_object_or_404(VehicleListing.objects.public(), pk=listing_id)
        photo = get_object_or_404(
            VehiclePhoto.objects.select_related("stored_object"), pk=photo_id, listing=listing
        )
        return photo_response(photo)
