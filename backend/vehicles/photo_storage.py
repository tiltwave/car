"""Private S3 bytes with durable cleanup after failed uploads/deletions."""

import logging
from datetime import timedelta

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from .models import PhotoObject, VehiclePhoto

logger = logging.getLogger(__name__)


class PhotoStorageUnavailable(APIException):
    status_code = 503
    default_detail = "Photo storage is temporarily unavailable. Please try again shortly."


def client():
    if not all(
        (
            settings.PHOTO_S3_ENDPOINT,
            settings.PHOTO_S3_BUCKET,
            settings.PHOTO_S3_ACCESS_KEY,
            settings.PHOTO_S3_SECRET_KEY,
        )
    ):
        raise PhotoStorageUnavailable()
    return boto3.client(
        "s3",
        endpoint_url=settings.PHOTO_S3_ENDPOINT,
        region_name=settings.PHOTO_S3_REGION,
        aws_access_key_id=settings.PHOTO_S3_ACCESS_KEY,
        aws_secret_access_key=settings.PHOTO_S3_SECRET_KEY,
        aws_session_token="",
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=5,
            read_timeout=20,
            retries={"max_attempts": 2},
        ),
    )


def put(obj, content):
    try:
        client().put_object(
            Bucket=settings.PHOTO_S3_BUCKET,
            Key=obj.key,
            Body=content,
            ContentType="image/jpeg",
            CacheControl="private, no-store",
        )
    except (BotoCoreError, ClientError) as exc:
        raise PhotoStorageUnavailable() from exc


def read(obj):
    try:
        response = client().get_object(Bucket=settings.PHOTO_S3_BUCKET, Key=obj.key)
        with response["Body"] as body:
            return body.read()
    except (BotoCoreError, ClientError) as exc:
        raise PhotoStorageUnavailable() from exc


def delete_bytes(obj):
    client().delete_object(Bucket=settings.PHOTO_S3_BUCKET, Key=obj.key)


def cleanup_object(object_id, *, abandoned=False):
    """Lock the intent so cleanup cannot race the attachment of an upload."""
    try:
        with transaction.atomic():
            obj = PhotoObject.objects.select_for_update().filter(pk=object_id).first()
            if not obj or VehiclePhoto.objects.filter(stored_object=obj).exists():
                return False
            eligible = obj.state == PhotoObject.State.DELETE or (
                abandoned
                and obj.state == PhotoObject.State.PENDING
                and obj.created_at < timezone.now() - timedelta(hours=1)
            )
            if not eligible:
                return False
            delete_bytes(obj)
            obj.delete()
            return True
    except (BotoCoreError, ClientError, PhotoStorageUnavailable):
        # The durable intent survives; the cleanup command retries without exposing secrets.
        logger.warning("Vehicle photo storage cleanup pending", extra={"object_id": str(object_id)})
        return False
