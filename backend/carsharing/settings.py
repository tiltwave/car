import os
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


DEBUG = env_bool("DJANGO_DEBUG", False)
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "local-development-secret-change-me")
if not DEBUG and SECRET_KEY == "local-development-secret-change-me":
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set to a non-development value.")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "core",
    "accounts.apps.AccountsConfig",
    "vehicles.apps.VehiclesConfig",
    "reservations.apps.ReservationsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    *([] if DEBUG else ["whitenoise.middleware.WhiteNoiseMiddleware"]),
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "carsharing.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
WSGI_APPLICATION = "carsharing.wsgi.application"
ASGI_APPLICATION = "carsharing.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "carsharing"),
        "USER": os.getenv("POSTGRES_USER", "carsharing"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", "local-development-only"),
        "HOST": os.getenv("POSTGRES_HOST", "db"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": int(os.getenv("POSTGRES_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Customer policy is intentionally separate from Django staff/admin passwords.
ACCOUNT_PASSWORD_VALIDATORS = [
    {**validator, "OPTIONS": {"min_length": 4}}
    if validator["NAME"] == "django.contrib.auth.password_validation.MinimumLengthValidator"
    else validator
    for validator in AUTH_PASSWORD_VALIDATORS
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Private object storage. Production values must be supplied explicitly (e.g. R2).
PHOTO_S3_ENDPOINT = os.getenv(
    "PHOTO_S3_ENDPOINT",
    os.getenv("LOCAL_S3_ENDPOINT_URL", "http://localhost:8333") if DEBUG else "",
)
PHOTO_S3_BUCKET = os.getenv(
    "PHOTO_S3_BUCKET", os.getenv("LOCAL_S3_BUCKET", "carsharing-local") if DEBUG else ""
)
PHOTO_S3_ACCESS_KEY = os.getenv(
    "PHOTO_S3_ACCESS_KEY", os.getenv("LOCAL_S3_ACCESS_KEY_ID", "carsharing-local") if DEBUG else ""
)
PHOTO_S3_SECRET_KEY = os.getenv(
    "PHOTO_S3_SECRET_KEY",
    os.getenv("LOCAL_S3_SECRET_ACCESS_KEY", "local-storage-only-change-me") if DEBUG else "",
)
PHOTO_S3_REGION = os.getenv("PHOTO_S3_REGION", "us-east-1" if DEBUG else "auto")
VEHICLE_PHOTO_MAX_COUNT = 5
VEHICLE_PHOTO_MIN_COUNT = int(os.getenv("VEHICLE_PHOTO_MIN_COUNT", "1"))
VEHICLE_PHOTO_MAX_BYTES = 10_000_000
VEHICLE_PHOTO_MAX_PIXELS = 50_000_000
VEHICLE_PHOTO_MAX_EDGE = 2400
# A hard resolution minimum remains optional; recommend 1200 x 800 in the UI.
VEHICLE_PHOTO_MIN_LONG_EDGE = int(os.getenv("VEHICLE_PHOTO_MIN_LONG_EDGE", "0"))
VEHICLE_PHOTO_MIN_SHORT_EDGE = int(os.getenv("VEHICLE_PHOTO_MIN_SHORT_EDGE", "0"))
if not 1 <= VEHICLE_PHOTO_MIN_COUNT <= VEHICLE_PHOTO_MAX_COUNT:
    raise ImproperlyConfigured("VEHICLE_PHOTO_MIN_COUNT must be between 1 and 5.")
DATA_UPLOAD_MAX_NUMBER_FILES = 1
FILE_UPLOAD_MAX_MEMORY_SIZE = 1_000_000


REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.AccountAuthentication"],
}

# No server-side idle/age expiry for customer logins. Browsers can still remove cookies.
ACCOUNT_COOKIE_NAME = "carsharing_session"
ACCOUNT_COOKIE_AGE = 34560000  # 400 days, renewed during use; not an authentication TTL.
ACCOUNT_CHALLENGE_TTL = 1800
ACCOUNT_CHALLENGE_ATTEMPTS = 5
ACCOUNT_EMAIL_SEND_LIMIT = 5  # Per normalized email per hour.
ACCOUNT_PASSWORD_LIMIT = 10  # Per normalized email per hour.
ACCOUNT_AUTH_IP_LIMIT = 60  # Authentication POSTs per direct client IP per hour.
ACCOUNT_EMAIL_ENABLED = env_bool("ACCOUNT_EMAIL_ENABLED", DEBUG)
EMAIL_BACKEND = os.getenv(
    "DJANGO_EMAIL_BACKEND",
    "accounts.email_backend.EmailBackend"
    if DEBUG
    else "django.core.mail.backends.dummy.EmailBackend",
)
EMAIL_FILE_PATH = os.getenv("DJANGO_EMAIL_FILE_PATH", str(BASE_DIR / ".local-emails"))
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "noreply@carsharing.test")
ACCOUNT_EMAIL_LINK_URL = os.getenv("ACCOUNT_EMAIL_LINK_URL", "http://127.0.0.1:3000/sign-in/email")
EMAIL_HOST = os.getenv("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 10

if not DEBUG and ACCOUNT_EMAIL_ENABLED:
    if EMAIL_BACKEND in {
        "accounts.email_backend.EmailBackend",
        "django.core.mail.backends.filebased.EmailBackend",
        "django.core.mail.backends.console.EmailBackend",
        "django.core.mail.backends.locmem.EmailBackend",
        "django.core.mail.backends.dummy.EmailBackend",
    }:
        raise ImproperlyConfigured("Production email requires a real delivery backend.")
    callback = urlsplit(ACCOUNT_EMAIL_LINK_URL)
    if callback.scheme != "https" or not callback.hostname or callback.query or callback.fragment:
        raise ImproperlyConfigured("Production email requires an HTTPS client callback URL.")
    if DEFAULT_FROM_EMAIL.endswith("@carsharing.test"):
        raise ImproperlyConfigured("Configure a verified production sending address.")

SPECTACULAR_SETTINGS = {
    "TITLE": "Car Sharing API",
    "DESCRIPTION": "Public API shared by the Car Sharing mobile and web clients.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", not DEBUG)
CSRF_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", not DEBUG)
SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", not DEBUG)
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_SECURE_HSTS_SECONDS", "0" if DEBUG else "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", not DEBUG)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "carsharing.logging.JsonFormatter"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "json"}},
    "root": {"handlers": ["console"], "level": os.getenv("DJANGO_LOG_LEVEL", "INFO")},
    "loggers": {
        "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
