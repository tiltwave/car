from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self):
        from . import (
            schema,  # noqa: F401
            signals,  # noqa: F401
        )
