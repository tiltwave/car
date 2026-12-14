"""Durable email intent; delivery failure never rolls back a reservation.

Retries can duplicate mail after an ambiguous provider response. No email proof,
contact details or provider exceptions are written to application logs.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from vehicles.availability import ETHIOPIA

from .models import ReservationEmail
from .services import manage_allowed, policy


def notification_enabled(event, config):
    if not config.email_enabled:
        return False
    if event.action == "approve":
        return config.email_approved
    if event.action in ("extend", "adjust_total", "return"):
        return config.email_updated
    if event.action == "canceled":
        return getattr(config, f"email_{event.reservation.canceled_role}_cancellation", False)
    return False


def retryable_emails():
    """Filter before the retry limit so paused email types cannot starve enabled ones."""
    config = policy()
    if not config.email_enabled:
        return ReservationEmail.objects.none()
    enabled = Q(pk__in=[])
    if config.email_approved:
        enabled |= Q(event__action="approve")
    if config.email_updated:
        enabled |= Q(event__action__in=["extend", "adjust_total", "return"])
    for role in ("renter", "owner", "admin"):
        if getattr(config, f"email_{role}_cancellation"):
            enabled |= Q(event__action="canceled", event__reservation__canceled_role=role)
    return ReservationEmail.objects.exclude(state="sent").filter(enabled)


def enqueue(event):
    row, config = event.reservation, policy()
    if not notification_enabled(event, config):
        return
    recipients = []
    subject = f"Reservation #{row.number}"
    if event.action == "approve":
        recipients = [row.renter.email]
        subject += " confirmed"
    elif event.action in ("extend", "adjust_total", "return") and row.confirmed_at:
        before = event.changes.get("before", {})
        if before.get("return_at") != str(row.return_at) or before.get("total") != str(row.total):
            recipients = [row.renter.email]
            subject += " updated"
    elif event.action == "canceled":
        recipients = [
            u.email
            for u in get_user_model()
            .objects.filter(is_active=True, is_staff=True)
            .exclude(email="")
            if manage_allowed(u)
        ]
        subject += " canceled — admin review needed"
    body = (
        f"{subject}\n\n{row.car_name}\n"
        f"Pickup: {row.pickup_at.astimezone(ETHIOPIA):%Y-%m-%d %H:%M}\n"
        f"Scheduled return: {row.return_at.astimezone(ETHIOPIA):%Y-%m-%d %H:%M}\n"
        f"Times are Ethiopia local time.\nTotal: {row.total} ETB\n"
        f"Pickup instructions: {row.pickup_instructions}\n"
        f"Return instructions: {row.return_instructions}\n"
    )
    if event.action == "canceled":
        body += (
            f"Canceled by: {row.canceled_role}\nReason: {row.cancellation_reason}\n"
            f"{row.cancellation_explanation}\nMark this cancellation seen in Django Admin.\n"
        )
    if event.action in ("extend", "adjust_total", "return") and recipients:
        body += f"Previous total: {event.changes['before']['total']} ETB\n"
    ids = [
        ReservationEmail.objects.create(event=event, recipient=email, subject=subject, body=body).pk
        for email in sorted(set(recipients))
        if email
    ]
    if ids:
        transaction.on_commit(lambda: deliver_many(ids), robust=True)


def deliver_many(ids):
    for id in ids:
        deliver(id)


@transaction.atomic
def deliver(id):
    # Holding this one outbox row prevents concurrent workers sending the same intent.
    item = ReservationEmail.objects.select_for_update().get(pk=id)
    if item.state == "sent":
        return
    if not notification_enabled(item.event, policy()):
        # Global controls also pause existing unsent intents. Never recall sent mail.
        return
    if not settings.ACCOUNT_EMAIL_ENABLED or settings.EMAIL_BACKEND in {
        "django.core.mail.backends.dummy.EmailBackend",
        "django.core.mail.backends.console.EmailBackend",
    }:
        # Preserve pending intents until an actual (or private local) backend is configured.
        return
    item.attempts += 1
    try:
        sent = send_mail(
            item.subject,
            item.body,
            settings.DEFAULT_FROM_EMAIL,
            [item.recipient],
            fail_silently=False,
        )
        if sent != 1:
            raise RuntimeError("Delivery not accepted")
    except Exception:
        item.state = "failed"
    else:
        item.state, item.sent_at = "sent", timezone.now()
    item.save(update_fields=["attempts", "state", "sent_at"])
