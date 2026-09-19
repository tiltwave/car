import uuid

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Account(models.Model):
    class State(models.TextChoices):
        ACTIVE = "active", "Active"
        DEACTIVATED = "deactivated", "Self-deactivated"
        SUSPENDED = "suspended", "Admin-suspended"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    name = models.CharField(max_length=150)
    email = models.EmailField(max_length=254)
    email_verified = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=64, blank=True)
    whatsapp_number = models.CharField(max_length=64, blank=True)
    state = models.CharField(max_length=16, choices=State, default=State.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_email_ci_unique"),
        ]
        permissions = [("manage_lifecycle", "Suspend and restore customer accounts")]

    def __str__(self):
        return self.name

    @property
    def can_authenticate(self):
        return self.state == self.State.ACTIVE and self.user.is_active and self.email_verified

    @property
    def rental_eligibility(self):
        reasons = []
        if self.state != self.State.ACTIVE or not self.user.is_active:
            reasons.append("account_inactive")
        if not self.email_verified:
            reasons.append("email_unverified")
        if not self.phone_number:
            reasons.append("phone_required")
        return {"eligible": not reasons, "reasons": reasons}


class LoginCredential(models.Model):
    class Kind(models.TextChoices):
        WEB = "web", "Browser session"
        MOBILE = "mobile", "Mobile bearer token"

    account = models.ForeignKey(Account, on_delete=models.PROTECT)
    digest = models.CharField(max_length=64, unique=True)
    kind = models.CharField(max_length=6, choices=Kind)
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.kind} session {self.pk}"


class EmailChallenge(models.Model):
    class Purpose(models.TextChoices):
        VERIFY = "verify", "Verify email"
        LOGIN = "login", "Sign in"
        REACTIVATE = "reactivate", "Reactivate account"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.PROTECT)
    purpose = models.CharField(max_length=10, choices=Purpose)
    code_digest = models.CharField(max_length=64)
    link_digest = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.purpose} challenge {self.pk}"


class RateBucket(models.Model):
    # HMAC keys avoid retaining raw email addresses or IPs in rate-limit records.
    key = models.CharField(max_length=64, primary_key=True)
    window = models.BigIntegerField()
    count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return "Authentication rate bucket"


class AccountEvent(models.Model):
    account = models.ForeignKey(Account, on_delete=models.PROTECT)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True
    )
    action = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.action
