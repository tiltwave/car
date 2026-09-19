import warnings
from io import BytesIO

from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener
from rest_framework.exceptions import ValidationError

register_heif_opener(thumbnails=False)


def normalize_photo(upload):
    if not upload.size or upload.size > settings.VEHICLE_PHOTO_MAX_BYTES:
        raise ValidationError({"photo": "Choose a photo no larger than 10 MB."})
    raw = upload.read(settings.VEHICLE_PHOTO_MAX_BYTES + 1)
    if len(raw) > settings.VEHICLE_PHOTO_MAX_BYTES:
        raise ValidationError({"photo": "Choose a photo no larger than 10 MB."})
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as original:
                if original.format not in {"JPEG", "PNG", "WEBP", "HEIF"}:
                    raise ValidationError({"photo": "Use JPEG, PNG, WebP, HEIC or HEIF."})
                if original.width * original.height > settings.VEHICLE_PHOTO_MAX_PIXELS:
                    raise ValidationError({"photo": "Choose a photo with at most 50 megapixels."})
                if getattr(original, "is_animated", False):
                    raise ValidationError(
                        {"photo": "Choose a still photo rather than an animation."}
                    )
                original.load()  # Decode actual image bytes, not the filename or claimed MIME type.
                oriented = ImageOps.exif_transpose(original)
                long_edge, short_edge = sorted(oriented.size, reverse=True)
                if (
                    long_edge < settings.VEHICLE_PHOTO_MIN_LONG_EDGE
                    or short_edge < settings.VEHICLE_PHOTO_MIN_SHORT_EDGE
                ):
                    raise ValidationError(
                        {
                            "photo": (
                                f"Photo must be at least {settings.VEHICLE_PHOTO_MIN_LONG_EDGE} "
                                "pixels on the longer side and "
                                f"{settings.VEHICLE_PHOTO_MIN_SHORT_EDGE} on the shorter side."
                            )
                        }
                    )
                oriented.thumbnail(
                    (settings.VEHICLE_PHOTO_MAX_EDGE, settings.VEHICLE_PHOTO_MAX_EDGE),
                    Image.Resampling.LANCZOS,
                )
                # Fresh RGB canvas strips EXIF/GPS/XMP; flatten transparency on white.
                clean = Image.new("RGB", oriented.size, "white")
                if "A" in oriented.getbands() or "transparency" in oriented.info:
                    rgba = oriented.convert("RGBA")
                    clean.paste(rgba, mask=rgba.getchannel("A"))
                else:
                    clean.paste(oriented.convert("RGB"))
                output = BytesIO()
                clean.save(output, format="JPEG", quality=88, optimize=True)
                return output.getvalue(), clean.width, clean.height
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        SyntaxError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise ValidationError(
            {
                "photo": "This photo cannot be read. "
                "Choose a valid JPEG, PNG, WebP, HEIC or HEIF image."
            }
        ) from exc
