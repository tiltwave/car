from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Exists, OuterRef
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html, format_html_join
from rest_framework.exceptions import APIException

from . import (
    discovery_admin,  # noqa: F401 — register discovery administration
    photo_services,
    services,
)
from .models import AvailabilityPolicy, ListingEvent, SuggestedRate, VehicleListing, VehiclePhoto
from .photo_views import photo_response


class AvailabilityPolicyForm(forms.ModelForm):
    expected_revision = forms.IntegerField(widget=forms.HiddenInput)

    class Meta:
        model = AvailabilityPolicy
        fields = ["gap_hours"]
        help_texts = {
            "gap_hours": (
                "Global preparation hours after return; initially 12. Future reservations "
                "retain their own gap when this setting changes."
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["expected_revision"].initial = self.instance.revision

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        current = AvailabilityPolicy.objects.select_for_update().get(pk=1)
        if current.revision != data["expected_revision"]:
            raise forms.ValidationError(
                "Gap hours changed in another session. Reload before saving."
            )
        return data


@admin.register(AvailabilityPolicy)
class AvailabilityPolicyAdmin(admin.ModelAdmin):
    form = AvailabilityPolicyForm
    list_display = ["__str__", "gap_hours", "revision", "updated_at"]
    readonly_fields = ["revision", "updated_at"]
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        # ModelAdmin POST is atomic; the form holds the singleton lock through this save.
        obj.revision += 1
        super().save_model(request, obj, form, change)


class ListingAdminForm(forms.ModelForm):
    expected_revision = forms.IntegerField(widget=forms.HiddenInput)
    available_for_rental = forms.TypedChoiceField(
        label="Available for rental",
        choices=[("yes", "Yes"), ("no", "No")],
        coerce=lambda value: value == "yes",
        help_text=(
            "Yes: show this car to renters. Requires approval, prices for all offered options, "
            "and an active, verified owner. No: hide this car by pausing it. "
            "When approving, choose Yes to publish or No to keep it paused. "
            "This does not check availability for specific dates."
        ),
    )
    decision = forms.ChoiceField(
        choices=[
            ("save", "Save details/prices only"),
            ("approve", "Approve pending listing"),
            ("reject", "Reject pending listing"),
            ("suspend", "Suspend listing"),
            ("restore", "Restore suspended listing to pending review"),
        ]
    )
    decision_note = forms.CharField(
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Required for rejection/suspension. Visible to the owner, never public.",
    )

    class Meta:
        model = VehicleListing
        fields = services.EDITABLE_FIELDS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["expected_revision"].initial = self.instance.revision
            self.fields["available_for_rental"].initial = (
                "yes"
                if VehicleListing.objects.public().filter(pk=self.instance.pk).exists()
                else "no"
            )

    def availability_choice(self):
        # Price-only editors may read availability, but cannot change the pause flag.
        if self.actor.has_perm("vehicles.manage_listings"):
            return self.cleaned_data["available_for_rental"]
        return None

    def clean(self):
        data = super().clean()
        if self.errors or not self.instance.pk:
            return data
        try:
            # Django's admin POST is atomic. Keep these locks through save_model.
            services.check_admin(self.actor, data["decision"])
            owner = services.lock_owner(self.instance.owner_id)
            listing = services.lock_listing(self.instance.pk, owner.pk, data["expected_revision"])
            available = self.availability_choice()
            services.check_admin_availability(self.actor, listing, available)
            values = {key: data[key] for key in services.EDITABLE_FIELDS}
            services.apply_admin(
                listing, owner, values, data["decision"], data["decision_note"], available
            )
            self.instance.status = listing.status
            self.instance.is_paused = listing.is_paused
        except APIException as exc:
            if isinstance(exc.detail, dict):
                for field, detail in exc.detail.items():
                    messages = detail if isinstance(detail, list) else [detail]
                    self.add_error(
                        field if field in self.fields else None,
                        forms.ValidationError([str(message) for message in messages]),
                    )
            else:
                messages = exc.detail if isinstance(exc.detail, list) else [exc.detail]
                raise forms.ValidationError([str(message) for message in messages]) from None
        return data


class RentalAvailabilityFilter(admin.SimpleListFilter):
    title = "available for rental"
    parameter_name = "available_for_rental"

    def lookups(self, request, model_admin):
        return [("yes", "Yes"), ("no", "No")]

    def queryset(self, request, queryset):
        if self.value() in ("yes", "no"):
            return queryset.filter(_rental_available=self.value() == "yes")
        return queryset


@admin.register(VehicleListing)
class VehicleListingAdmin(admin.ModelAdmin):
    form = ListingAdminForm
    list_display = [
        "make",
        "model",
        "model_year",
        "owner",
        "status",
        "available_for_rental",
        "revision",
    ]
    list_filter = ["status", RentalAvailabilityFilter, "category", "condition", "city"]
    search_fields = ["make", "model", "city", "neighborhood", "owner__name"]
    readonly_fields = [
        "photo_gallery",
        "id",
        "owner",
        "currency",
        "status",
        "review_note",
        "revision",
        "created_at",
        "updated_at",
    ]
    actions = None

    @admin.display(description="Vehicle photos")
    def photo_gallery(self, obj):
        photos = obj.photos.select_related("uploaded_by", "reviewed_by")
        if not photos:
            return "No photos. The owner must upload the required photos before approval."
        return format_html_join(
            "",
            '<div style="display:inline-block;vertical-align:top;'
            'margin:0 20px 20px 0;max-width:280px">'
            '<a href="{}" target="_blank" rel="noopener"><img src="{}" alt="Vehicle photo" '
            'style="width:260px;max-width:100%;height:180px;object-fit:contain"></a>'
            "<p>{}</p><p>Uploaded by {}<br>{}</p><p>Reviewed by admin: {}<br>{}</p>"
            '<p><a href="{}">Mark reviewed</a> · <a href="{}">Delete photo</a></p></div>',
            (
                (
                    reverse("admin:vehicle-photo-content", args=[obj.pk, photo.pk]),
                    reverse("admin:vehicle-photo-content", args=[obj.pk, photo.pk]),
                    "Cover photo" if photo.is_cover else "Photo",
                    photo.uploaded_by,
                    photo.uploaded_at,
                    "Yes" if photo.reviewed_at else "No",
                    f"{photo.reviewed_by} · {photo.reviewed_at}" if photo.reviewed_at else "",
                    reverse("admin:vehicle-photo-action", args=[obj.pk, photo.pk, "review"]),
                    reverse("admin:vehicle-photo-action", args=[obj.pk, photo.pk, "delete"]),
                )
                for photo in photos
            ),
        )

    def get_urls(self):
        return [
            path(
                "<uuid:listing_id>/photos/<uuid:photo_id>/content/",
                self.admin_site.admin_view(self.photo_content),
                name="vehicle-photo-content",
            ),
            path(
                "<uuid:listing_id>/photos/<uuid:photo_id>/<str:action>/",
                self.admin_site.admin_view(self.photo_action),
                name="vehicle-photo-action",
            ),
        ] + super().get_urls()

    def photo_content(self, request, listing_id, photo_id):
        listing = get_object_or_404(VehicleListing, pk=listing_id)
        if not self.has_view_or_change_permission(request, listing):
            raise PermissionDenied
        photo = get_object_or_404(VehiclePhoto, pk=photo_id, listing=listing)
        try:
            return photo_response(photo)
        except APIException as exc:
            from django.http import HttpResponse

            return HttpResponse(str(exc.detail), status=exc.status_code)

    def photo_action(self, request, listing_id, photo_id, action, *, from_queue=False):
        if not self.has_change_permission(request) or not request.user.has_perm(
            "vehicles.manage_listings"
        ):
            raise PermissionDenied
        if action not in {"review", "delete"}:
            raise PermissionDenied
        listing = get_object_or_404(VehicleListing, pk=listing_id)
        photo = get_object_or_404(VehiclePhoto, pk=photo_id, listing=listing)
        back_url = (
            reverse("admin:vehicles_vehiclephoto_changelist")
            if from_queue
            else reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        )

        class ActionForm(forms.Form):
            revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

        form = ActionForm(
            request.POST if request.method == "POST" else None,
            initial={"revision": listing.revision},
        )
        if request.method == "POST" and form.is_valid():
            try:
                photo_services.admin_action(
                    request.user, listing.pk, photo.pk, form.cleaned_data["revision"], action
                )
                self.message_user(
                    request, "Photo deleted." if action == "delete" else "Photo marked reviewed."
                )
                return HttpResponseRedirect(back_url)
            except APIException as exc:
                detail = exc.detail if isinstance(exc.detail, list) else [exc.detail]
                form.add_error(None, " ".join(str(item) for item in detail))
        return TemplateResponse(
            request,
            "admin/vehicles/photo_action.html",
            {
                **self.admin_site.each_context(request),
                "opts": self.model._meta,
                "title": "Delete photo" if action == "delete" else "Mark photo reviewed",
                "listing": listing,
                "photo": photo,
                "action": action,
                "form": form,
                "back_url": back_url,
                "back_label": "Back to photo queue" if from_queue else "Back to car",
                "image_url": reverse("admin:vehicle-photo-content", args=[listing.pk, photo.pk]),
            },
        )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                _rental_available=Exists(VehicleListing.objects.public().filter(pk=OuterRef("pk")))
            )
        )

    @admin.display(boolean=True, description="Available for rental", ordering="_rental_available")
    def available_for_rental(self, obj):
        if hasattr(obj, "_rental_available"):
            return obj._rental_available
        return VehicleListing.objects.public().filter(pk=obj.pk).exists()

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_form(self, request, obj=None, **kwargs):
        base_form = super().get_form(request, obj, **kwargs)

        class ActorForm(base_form):
            actor = request.user

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if "decision" in self.fields and not request.user.has_perm(
                    "vehicles.manage_listings"
                ):
                    self.fields["decision"].choices = [("save", "Save details/prices only")]
                    self.fields["available_for_rental"].disabled = True

        return ActorForm

    def save_model(self, request, obj, form, change):
        listing = services.admin_change(
            request.user,
            obj.pk,
            form.cleaned_data["expected_revision"],
            {key: form.cleaned_data[key] for key in services.EDITABLE_FIELDS},
            form.cleaned_data["decision"],
            form.cleaned_data["decision_note"],
            available_for_rental=form.availability_choice(),
        )
        # Preserve the exact saved revision/state in admin logs and response handling.
        for field in obj._meta.concrete_fields:
            setattr(obj, field.attname, getattr(listing, field.attname))


class PhotoReviewFilter(admin.SimpleListFilter):
    title = "reviewed by admin"
    parameter_name = "reviewed"

    def value(self):
        value = super().value()
        return value if value in {"no", "yes", "all"} else "no"

    def lookups(self, request, model_admin):
        return [("no", "No — awaiting review"), ("yes", "Yes — reviewed"), ("all", "All photos")]

    def choices(self, changelist):
        for value, label in self.lookup_choices:
            yield {
                "selected": self.value() == value,
                "query_string": changelist.get_query_string({self.parameter_name: value}),
                "display": label,
            }

    def queryset(self, request, queryset):
        if self.value() != "all":
            return queryset.filter(reviewed_at__isnull=self.value() == "no")
        return queryset


@admin.register(VehiclePhoto)
class VehiclePhotoAdmin(admin.ModelAdmin):
    """Read-only queue; mutations use the existing locked listing photo service."""

    list_display = [
        "preview",
        "car",
        "uploaded_by",
        "uploaded_at",
        "reviewed_by_admin",
        "reviewed_by",
        "reviewed_at",
    ]
    list_display_links = None
    list_filter = [PhotoReviewFilter]
    search_fields = [
        "listing__make",
        "listing__model",
        "listing__owner__name",
        "uploaded_by__username",
    ]
    ordering = ["uploaded_at", "id"]
    list_per_page = 25
    actions = None
    readonly_fields = [field.name for field in VehiclePhoto._meta.fields]

    def has_module_permission(self, request):
        return self.has_view_permission(request)

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("vehicles.view_vehiclelisting") or request.user.has_perm(
            "vehicles.change_vehiclelisting"
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("listing", "listing__owner", "uploaded_by", "reviewed_by")
        )

    def get_list_display(self, request):
        if request.user.has_perm("vehicles.change_vehiclelisting") and request.user.has_perm(
            "vehicles.manage_listings"
        ):
            return [*self.list_display, "review_actions"]
        return self.list_display

    @admin.display(description="Photo")
    def preview(self, obj):
        url = reverse("admin:vehicle-photo-content", args=[obj.listing_id, obj.pk])
        return format_html(
            '<a href="{}" target="_blank" rel="noopener"><img src="{}" alt="Photo of {}" '
            'loading="lazy" style="width:180px;height:120px;object-fit:contain"></a>',
            url,
            url,
            obj.listing,
        )

    @admin.display(description="Car", ordering="listing__make")
    def car(self, obj):
        return format_html(
            '<a href="{}">{}</a><br>Owner: {}',
            reverse("admin:vehicles_vehiclelisting_change", args=[obj.listing_id]),
            obj.listing,
            obj.listing.owner,
        )

    @admin.display(boolean=True, description="Reviewed by admin", ordering="reviewed_at")
    def reviewed_by_admin(self, obj):
        return obj.reviewed_at is not None

    @admin.display(description="Review actions")
    def review_actions(self, obj):
        actions = [("review", "Mark reviewed"), ("delete", "Delete photo")]
        if obj.reviewed_at is not None:
            actions = actions[1:]
        return format_html_join(
            " · ",
            '<a href="{}">{}</a>',
            (
                (reverse("admin:vehicle-photo-queue-action", args=[obj.pk, action]), label)
                for action, label in actions
            ),
        )

    def get_urls(self):
        return [
            path(
                "<uuid:photo_id>/review-action/<str:action>/",
                self.admin_site.admin_view(self.queue_action),
                name="vehicle-photo-queue-action",
            )
        ] + super().get_urls()

    def queue_action(self, request, photo_id, action):
        if not self.has_view_permission(request):
            raise PermissionDenied
        photo = get_object_or_404(VehiclePhoto, pk=photo_id)
        listing_admin = self.admin_site.get_model_admin(VehicleListing)
        return listing_admin.photo_action(
            request, photo.listing_id, photo.pk, action, from_queue=True
        )


@admin.register(SuggestedRate)
class SuggestedRateAdmin(admin.ModelAdmin):
    list_display = ["category", "age_band", "condition", "daily_rate", "driver_allowance"]
    list_filter = ["category", "age_band", "condition"]
    readonly_fields = ["updated_at"]


@admin.register(ListingEvent)
class ListingEventAdmin(admin.ModelAdmin):
    list_display = ["listing", "action", "actor", "revision", "created_at"]
    list_filter = ["action"]
    readonly_fields = ["listing", "actor", "action", "revision", "changes", "note", "created_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
