from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models.functions import Lower, Trim
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html

from . import discovery, services
from .models import ListingEvent, ListingPromotion, Neighborhood, SearchPolicy, VehicleListing, Zone


class ZoneForm(forms.ModelForm):
    class Meta:
        model = Zone
        fields = ["is_active"]

    def clean_is_active(self):
        active = self.cleaned_data["is_active"]
        if (
            self.instance.pk
            and not active
            and SearchPolicy.objects.filter(default_neighborhood__zone=self.instance).exists()
        ):
            raise forms.ValidationError(
                "Choose another default search neighborhood before disabling this zone."
            )
        return active


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    form = ZoneForm
    list_display = ["__str__", "is_active"]
    actions = None


@admin.register(Neighborhood)
class NeighborhoodAdmin(admin.ModelAdmin):
    list_display = ["name", "zone", "is_active"]
    list_filter = ["zone", "is_active"]
    search_fields = ["name"]
    actions = None

    def has_delete_permission(self, request, obj=None):
        if obj and (
            obj.listings.exists()
            or obj.default_for_search.exists()
            or VehicleListing.objects.annotate(
                _city=Lower(Trim("city")), _name=Lower(Trim("neighborhood"))
            )
            .filter(_city=obj.city.lower(), _name=obj.name.lower())
            .exists()
        ):
            return False
        return super().has_delete_permission(request, obj)


class SearchPolicyForm(forms.ModelForm):
    class Meta:
        model = SearchPolicy
        fields = ["default_neighborhood", "location_weight", "price_weight", "condition_weight"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["default_neighborhood"].queryset = Neighborhood.objects.filter(
            is_active=True, zone__is_active=True
        )


class RankingPreviewForm(forms.Form):
    neighborhood = forms.ModelChoiceField(queryset=Neighborhood.objects.none(), required=False)
    pickup_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    pickup_time = forms.TimeField(required=False, widget=forms.TimeInput(attrs={"type": "time"}))
    return_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    driver = forms.ChoiceField(
        choices=[
            ("any", "Any"),
            ("with_driver", "With driver"),
            ("without_driver", "Without driver"),
        ]
    )
    location_weight = forms.IntegerField(min_value=0, max_value=100)
    price_weight = forms.IntegerField(min_value=0, max_value=100)
    condition_weight = forms.IntegerField(min_value=0, max_value=100)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["neighborhood"].queryset = Neighborhood.objects.filter(
            is_active=True, zone__is_active=True
        )


@admin.register(SearchPolicy)
class SearchPolicyAdmin(admin.ModelAdmin):
    form = SearchPolicyForm
    readonly_fields = ["ranking_preview"]
    actions = None

    def has_add_permission(self, request):
        return not SearchPolicy.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Test ranking before saving")
    def ranking_preview(self, obj):
        return format_html(
            '<a href="{}">Preview search ranking</a>', reverse("admin:vehicle-ranking-preview")
        )

    def get_urls(self):
        return [
            path(
                "preview/", self.admin_site.admin_view(self.preview), name="vehicle-ranking-preview"
            )
        ] + super().get_urls()

    def preview(self, request):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied
        policy = discovery.search_policy()
        form = RankingPreviewForm(
            request.GET or None,
            initial={
                "driver": "any",
                "neighborhood": policy.default_neighborhood_id,
                **{
                    key: getattr(policy, key)
                    for key in ("location_weight", "price_weight", "condition_weight")
                },
            },
        )
        result = None
        if form.is_bound and form.is_valid():
            values = form.cleaned_data.copy()
            for key in ("location_weight", "price_weight", "condition_weight"):
                setattr(policy, key, values.pop(key))
            try:
                policy.clean()
                values = {key: value for key, value in values.items() if value is not None}
                if values.get("neighborhood"):
                    values["neighborhood"] = values["neighborhood"].pk
                query = discovery.SearchQuerySerializer(data=values, context={"policy": policy})
                if query.is_valid():
                    result = discovery.search(query.validated_data, policy=policy)
                else:
                    form.add_error(None, str(query.errors))
            except ValidationError as exc:
                form.add_error(None, str(exc))
        return TemplateResponse(
            request,
            "admin/vehicles/ranking_preview.html",
            {
                **self.admin_site.each_context(request),
                "title": "Ranking preview — no changes saved",
                "form": form,
                "result": result,
            },
        )


@admin.register(ListingPromotion)
class ListingPromotionAdmin(admin.ModelAdmin):
    list_display = ["listing", "bonus"]
    autocomplete_fields = ["listing"]
    actions = None

    def get_readonly_fields(self, request, obj=None):
        return ["listing"] if obj else []

    def has_add_permission(self, request):
        return request.user.has_perm("vehicles.manage_listings") and super().has_add_permission(
            request
        )

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm("vehicles.manage_listings") and super().has_change_permission(
            request, obj
        )

    def has_delete_permission(self, request, obj=None):
        return False  # Set the bonus to zero instead; retain the audit trail.

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        services.check_admin(request.user, "approve")
        services.lock_owner(obj.listing.owner_id)
        listing = VehicleListing.objects.select_for_update().get(pk=obj.listing_id)
        previous = ListingPromotion.objects.filter(listing=listing).first()
        old = previous.bonus if previous else 0
        obj.save()
        listing.revision += 1
        listing.save(update_fields=["revision", "updated_at"])
        ListingEvent.objects.create(
            listing=listing,
            actor=request.user,
            action="promotion_updated",
            revision=listing.revision,
            changes={"promotion_bonus": {"from": old, "to": obj.bonus}},
        )
