from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Account, AccountEvent


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def revoke_disabled_user(sender, instance, **kwargs):
    if instance.is_active or kwargs.get("raw"):
        return
    from .services import revoke_account

    with transaction.atomic():
        account = Account.objects.select_for_update().filter(user=instance).first()
        if account:
            if account.state == Account.State.ACTIVE:
                account.state = Account.State.SUSPENDED
                account.save(update_fields=["state", "updated_at"])
                AccountEvent.objects.create(account=account, action="user_disabled")
            revoke_account(account)
