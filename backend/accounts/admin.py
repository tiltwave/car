from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Account, AccountEvent
from .serializers import PhoneField
from .services import set_state


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "email_verified", "state", "created_at"]
    list_filter = ["state", "email_verified"]
    search_fields = ["name", "email"]
    readonly_fields = ["id", "user", "email", "email_verified", "state", "created_at", "updated_at"]
    actions = ["suspend", "restore"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_manage_lifecycle_permission(self, request):
        return request.user.has_perm("accounts.manage_lifecycle")

    def save_model(self, request, obj, form, change):
        # Never save a stale readonly lifecycle/verification value over a concurrent suspension.
        Account.objects.filter(pk=obj.pk).update(
            name=obj.name,
            phone_number=obj.phone_number,
            whatsapp_number=obj.whatsapp_number,
            updated_at=timezone.now(),
        )

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)

        class ValidatedForm(form):
            def clean(self):
                data = super().clean()
                for field in ("phone_number", "whatsapp_number"):
                    if field in data:
                        try:
                            data[field] = PhoneField().run_validation(data[field])
                        except ValidationError:
                            self.add_error(
                                field,
                                forms.ValidationError(
                                    "Enter at least two digits (maximum 64 characters)."
                                ),
                            )
                return data

        return ValidatedForm

    def transition(self, request, queryset, state, action):
        for account_id in queryset.values_list("pk", flat=True):
            with transaction.atomic():
                account = (
                    Account.objects.select_for_update().select_related("user").get(pk=account_id)
                )
                if account.user_id == request.user.pk or (
                    account.user.is_staff and not request.user.is_superuser
                ):
                    self.message_user(
                        request, "Cannot change this staff account.", messages.WARNING
                    )
                    continue
                set_state(account, state, request.user, action)
                self.log_change(request, account, action)

    @admin.action(description="Suspend selected accounts", permissions=["manage_lifecycle"])
    def suspend(self, request, queryset):
        self.transition(request, queryset, Account.State.SUSPENDED, "admin_suspended")

    @admin.action(description="Restore selected accounts", permissions=["manage_lifecycle"])
    def restore(self, request, queryset):
        self.transition(request, queryset, Account.State.ACTIVE, "admin_restored")


@admin.register(AccountEvent)
class AccountEventAdmin(admin.ModelAdmin):
    list_display = ["account", "action", "actor", "created_at"]
    readonly_fields = ["account", "action", "actor", "created_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


User = get_user_model()
admin.site.unregister(User)


@admin.register(User)
class ProtectedUserAdmin(UserAdmin):
    readonly_fields = [*UserAdmin.readonly_fields, "is_active"]

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj and Account.objects.filter(user=obj).exists():
            fields.append("email")
        return fields

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False
