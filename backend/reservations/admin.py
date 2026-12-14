from datetime import timedelta

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from rest_framework.exceptions import APIException

from vehicles.availability import ETHIOPIA

from . import services
from .models import (
    CancellationReason,
    Reservation,
    ReservationEmail,
    ReservationEvent,
    ReservationSettings,
)

ACTION_GROUPS = {
    "approve": "status",
    "decline": "status",
    "adjust_total": "price",
    "collected": "pickup",
    "not_collected": "pickup",
    "extend": "extension",
    "return": "return",
    "cancel": "cancellation",
    "seen": "seen",
}
GROUP_FIELDS = {
    "status": ("pickup_instructions", "return_instructions"),
    "price": ("total",),
    "pickup": ("actual_pickup_at",),
    "extension": ("scheduled_return_at", "total"),
    "return": ("actual_return_at", "total"),
    "cancellation": ("reason", "explanation"),
    "seen": (),
}


def management_controls(row):
    """Presentation eligibility only; locked services remain authoritative on submit."""
    now = timezone.now()
    open_return = not row.return_verified_at and (
        row.status == "approved" or row.return_outstanding
    )
    return {
        "status": row.status == "pending",
        "approve": row.status == "pending" and row.pickup_at > now,
        "price": True,
        "pickup": open_return or bool(row.return_verified_at),
        "extension": open_return and row.status == "approved" and row.pickup_state == "collected",
        "return": open_return or bool(row.return_verified_at),
        "cancellation": row.status in ("pending", "approved") and not row.return_verified_at,
        "seen": row.status == "canceled" and not row.seen_at,
    }


class QueueFilter(admin.SimpleListFilter):
    title = "Work queue"
    parameter_name = "queue"

    def lookups(self, request, model_admin):
        return [
            ("pending", "Pending approval"),
            ("pickup", "Verify pickup"),
            ("return", "Verify return / blocked cars"),
            ("cancel", "Cancellations not seen"),
            ("active", "Active rentals / review flags"),
        ]

    def queryset(self, request, queryset):
        now = timezone.now()
        if self.value() == "pending":
            return queryset.filter(status="pending")
        if self.value() == "pickup":
            return queryset.filter(
                status="approved",
                pickup_at__lte=now,
                pickup_state__in=["unknown", "not_collected"],
                return_verified_at=None,
            )
        if self.value() == "return":
            return queryset.filter(
                Q(status="approved", return_at__lte=now) | Q(return_outstanding=True),
                return_verified_at=None,
            )
        if self.value() == "cancel":
            return queryset.filter(status="canceled", seen_at=None)
        if self.value() == "active":
            return queryset.filter(
                Q(status__in=["pending", "approved"]) | Q(return_outstanding=True)
            )
        return queryset


class ActionForm(forms.Form):
    revision = forms.IntegerField(widget=forms.HiddenInput)
    action = forms.ChoiceField(
        choices=[
            ("approve", "Approve reservation"),
            ("decline", "Decline pending request"),
            ("collected", "Verify: car collected"),
            ("not_collected", "Verify: car NOT collected"),
            ("extend", "Change scheduled return"),
            ("adjust_total", "Adjust reservation total only"),
            ("return", "Confirm physical return"),
            ("cancel", "Cancel reservation immediately"),
            ("seen", "Mark cancellation seen"),
        ]
    )
    pickup_instructions = forms.CharField(
        required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 3})
    )
    return_instructions = forms.CharField(
        required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 3})
    )
    total = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=14,
        decimal_places=2,
        label="Total ETB",
    )
    actual_return_at = forms.DateTimeField(
        required=False,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
        label="Actual return date and time",
    )
    actual_pickup_at = forms.DateTimeField(
        required=False,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
        label="Actual pickup date and time",
    )
    scheduled_return_at = forms.DateTimeField(
        required=False,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
        label="Scheduled return",
    )
    reason = forms.ModelChoiceField(
        queryset=CancellationReason.objects.none(), required=False, label="Cancel"
    )
    explanation = forms.CharField(
        required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 2})
    )

    def __init__(self, *args, operation=None, reservation=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["reason"].queryset = CancellationReason.objects.filter(active=True, admin=True)
        if operation:
            allowed = {"revision", "action", *GROUP_FIELDS[operation]}
            for name in list(self.fields):
                if name not in allowed:
                    del self.fields[name]
            self.fields["action"].choices = [
                choice
                for choice in self.fields["action"].choices
                if ACTION_GROUPS[choice[0]] == operation
            ]
            self.fields["action"].widget = forms.HiddenInput()
            if operation in ("pickup", "return"):
                field = self.fields["action"]
                field.widget = forms.Select(attrs={"data-handover-status": ""})
                field.label = "Pickup status" if operation == "pickup" else "Return status"
                if operation == "pickup":
                    field.choices = [
                        ("", "Awaiting confirmation"),
                        ("collected", "Car picked up"),
                        ("not_collected", "Car not picked up"),
                    ]
                    if reservation and reservation.pickup_state == "collected":
                        field.choices = [("collected", "Car picked up")]
                else:
                    field.choices = [("", "Awaiting confirmation"), ("return", "Car returned")]
                    if reservation and reservation.return_verified_at:
                        field.choices = [("return", "Car returned")]
                self.fields[
                    "actual_pickup_at" if operation == "pickup" else "actual_return_at"
                ].widget.attrs["data-handover-date"] = ""
            self.order_fields(["revision", "action", *GROUP_FIELDS[operation]])
            if operation == "extension":
                self.fields["scheduled_return_at"].required = True
                self.fields["scheduled_return_at"].widget.attrs["data-duration-input"] = ""
            if operation == "return":
                self.fields["actual_return_at"].required = True
                self.fields["actual_return_at"].widget.attrs.update(
                    {"data-duration-input": "", "data-duration-mode": "actual"}
                )

    def clean(self):
        data = super().clean()
        if (
            "actual_pickup_at" in self.fields
            and data.get("action") == "collected"
            and not data.get("actual_pickup_at")
        ):
            self.add_error("actual_pickup_at", "Select the actual pickup date and time.")
        if data.get("action") == "cancel" and not data.get("reason"):
            self.add_error("reason", "Select a cancellation reason.")
        if data.get("action") == "adjust_total" and data.get("total") is None:
            self.add_error("total", "Enter the new total in ETB.")
        if data.get("total") is not None and data.get("action") not in (
            "adjust_total",
            "extend",
            "return",
        ):
            self.add_error("total", "Use Adjust reservation total only to change the price first.")
        return data


class ManagedAdmin(admin.ModelAdmin):
    actions = None

    def changelist_view(self, request, extra_context=None):
        with timezone.override(ETHIOPIA):
            response = super().changelist_view(request, extra_context)
            if isinstance(response, TemplateResponse):
                response.render()
            return response

    def change_view(self, request, object_id, form_url="", extra_context=None):
        with timezone.override(ETHIOPIA):
            response = super().change_view(request, object_id, form_url, extra_context)
            if isinstance(response, TemplateResponse):
                response.render()
            return response

    def has_module_permission(self, request):
        return services.manage_allowed(request.user)

    def has_view_permission(self, request, obj=None):
        return services.manage_allowed(request.user)

    def has_change_permission(self, request, obj=None):
        return services.manage_allowed(request.user)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Reservation)
class ReservationAdmin(ManagedAdmin):
    list_display = [
        "number",
        "car_name",
        "renter",
        "status",
        "pickup_at",
        "return_at",
        "total",
        "pickup_state",
        "seen_at",
        "review",
        "manage",
    ]
    list_filter = [QueueFilter, "status", "pickup_state"]
    search_fields = ["=number", "car_name", "renter__name", "renter__email"]
    list_per_page = 25
    readonly_fields = [f.name for f in Reservation._meta.fields] + ["manage", "review"]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("renter__user", "listing__owner__user")

    @admin.display(description="Review flags")
    def review(self, obj):
        return " • ".join(services.review_flags(obj)) or "—"

    @admin.display(description="Actions")
    def manage(self, obj):
        return format_html(
            '<a href="{}">Manage reservation</a>',
            reverse("admin:reservation-manage", args=[obj.id]),
        )

    def get_urls(self):
        return [
            path(
                "<uuid:id>/duration/",
                self.admin_site.admin_view(self.duration_view),
                name="reservation-duration",
            ),
            path(
                "<uuid:id>/manage/",
                self.admin_site.admin_view(self.manage_view),
                name="reservation-manage",
            ),
        ] + super().get_urls()

    def duration_view(self, request, id):
        if not services.manage_allowed(request.user):
            raise PermissionDenied
        row = get_object_or_404(self.get_queryset(request), id=id)
        with timezone.override(ETHIOPIA):
            try:
                returned = ActionForm.base_fields["actual_return_at"].clean(
                    request.GET.get("return_at", "")
                )
                if returned is None:
                    raise forms.ValidationError("Missing return time")
                duration = (
                    services.handover_duration(row, returned)
                    if request.GET.get("mode") == "actual"
                    else services.rental_duration(row.pickup_at, returned)
                )
            except (forms.ValidationError, APIException):
                response = JsonResponse(
                    {"duration": "Choose a valid return at or after pickup."}, status=400
                )
            else:
                response = JsonResponse({"duration": duration})
        response["Cache-Control"] = "no-store"
        return response

    def manage_view(self, request, id):
        if not services.manage_allowed(request.user):
            raise PermissionDenied
        row = get_object_or_404(self.get_queryset(request), id=id)
        with timezone.override(ETHIOPIA):
            posted_group = ACTION_GROUPS.get(request.POST.get("action"), "status")
            forms_by_group = {}
            for group in GROUP_FIELDS:
                initial = {
                    "revision": row.revision,
                    "pickup_instructions": row.pickup_instructions,
                    "return_instructions": row.return_instructions,
                    "scheduled_return_at": row.return_at.astimezone(ETHIOPIA),
                    "actual_return_at": (row.actual_return_at or timezone.now()).astimezone(
                        ETHIOPIA
                    ),
                    "actual_pickup_at": (row.actual_pickup_at or timezone.now()).astimezone(
                        ETHIOPIA
                    ),
                }
                if group == "pickup":
                    initial["action"] = "" if row.pickup_state == "unknown" else row.pickup_state
                if group == "return":
                    initial["action"] = "return" if row.return_verified_at else ""
                if group == "price":
                    initial["total"] = row.total
                form = ActionForm(
                    request.POST if request.method == "POST" and group == posted_group else None,
                    initial=initial,
                    operation=group,
                    reservation=row,
                    auto_id=f"id_{group}_%s",
                )
                if "total" in form.fields:
                    form.fields["total"].widget.attrs["placeholder"] = str(row.total)
                forms_by_group[group] = form
            form = forms_by_group[posted_group]
            if request.method == "POST" and form.is_valid():
                data = form.cleaned_data.copy()
                reason = data.pop("reason", None)
                if data["action"] == "extend":
                    data["extension_return_at"] = data.pop("scheduled_return_at")
                try:
                    services.admin_action(
                        request.user, id, reason_id=reason.pk if reason else None, **data
                    )
                except APIException as error:
                    form.add_error(None, str(error.detail))
                else:
                    feedback = {
                        "collected": "Pickup saved.",
                        "not_collected": "Pickup status saved — Car not picked up.",
                        "return": "Return saved.",
                    }.get(data["action"], "Reservation updated.")
                    self.message_user(request, feedback, messages.SUCCESS)
                    return redirect(request.path)
            duration = services.handover_duration(row)
            pickup_status = {
                "unknown": "Awaiting confirmation",
                "collected": "Car picked up",
                "not_collected": "Car not picked up",
            }[row.pickup_state]
            return TemplateResponse(
                request,
                "admin/reservations/manage.html",
                {
                    **self.admin_site.each_context(request),
                    "opts": self.model._meta,
                    "title": str(row),
                    "row": row,
                    "forms": forms_by_group,
                    "open_group": posted_group if request.method == "POST" else "",
                    "controls": management_controls(row),
                    "pickup_status": pickup_status,
                    "flags": services.review_flags(row),
                    "events": row.events.select_related("actor"),
                    "current_total": row.total,
                    "display_duration": duration,
                    "display_return": row.actual_return_at or row.return_at,
                    "display_total": format(row.total, ",.2f").rstrip("0").rstrip("."),
                    "display_original_total": format(row.original_total, ",.2f")
                    .rstrip("0")
                    .rstrip("."),
                    "pickup_deadline": row.pickup_at
                    + timedelta(hours=services.policy().pickup_grace_hours),
                    "return_grace": services.policy().return_grace_hours,
                },
            ).render()


@admin.register(ReservationSettings)
class SettingsAdmin(ManagedAdmin):
    fieldsets = [
        ("Handover guidance", {"fields": ["pickup_grace_hours", "return_grace_hours"]}),
        (
            "Essential reservation emails — global controls",
            {
                "description": (
                    "Keep these enabled for normal operation. Disabling essential emails is "
                    "discouraged: customers may miss confirmations or price changes, and admins "
                    "may miss cancellations. These settings apply to everyone, not individual "
                    "users. Customers cannot opt out. Account verification and sign-in emails "
                    "are separate. "
                    "Disabled types create no new emails; existing unsent emails pause until "
                    "re-enabled and retried. Reservation status and admin queues are unaffected."
                ),
                "fields": [
                    "email_enabled",
                    "email_approved",
                    "email_updated",
                    "email_renter_cancellation",
                    "email_owner_cancellation",
                    "email_admin_cancellation",
                ],
            },
        ),
    ]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if any(
            not getattr(obj, field.name)
            for field in obj._meta.fields
            if field.name.startswith("email_")
        ):
            self.message_user(
                request,
                "Essential reservation emails are disabled globally or for one or more types. "
                "Re-enable them as soon as possible; use the admin queues while email is off.",
                messages.WARNING,
            )

    def has_add_permission(self, request):
        return services.manage_allowed(request.user) and not ReservationSettings.objects.exists()


@admin.register(CancellationReason)
class ReasonAdmin(ManagedAdmin):
    list_display = ["text", "active", "renter", "owner", "admin"]
    list_filter = ["active", "renter", "owner", "admin"]

    def has_add_permission(self, request):
        return services.manage_allowed(request.user)

    def has_delete_permission(self, request, obj=None):
        return services.manage_allowed(request.user)


@admin.register(ReservationEvent)
class EventAdmin(ManagedAdmin):
    list_display = ["reservation", "action", "actor", "created_at"]
    readonly_fields = [f.name for f in ReservationEvent._meta.fields]


@admin.register(ReservationEmail)
class EmailAdmin(ManagedAdmin):
    list_display = ["id", "subject", "recipient", "state", "attempts", "sent_at"]
    list_filter = ["state"]
    readonly_fields = [f.name for f in ReservationEmail._meta.fields]
    actions = ["retry"]

    @admin.action(description="Retry selected pending/failed emails")
    def retry(self, request, queryset):
        if not services.manage_allowed(request.user):
            raise PermissionDenied
        from .notifications import deliver_many

        deliver_many(list(queryset.exclude(state="sent").values_list("id", flat=True)[:100]))
        self.message_user(request, "Processed selected email intents. Check delivery status.")
