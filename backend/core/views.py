from django.db import connections
from django.db.utils import OperationalError
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view
from rest_framework.response import Response


@require_GET
def health(request):
    """Liveness probe: the Django process can serve HTTP requests."""
    return JsonResponse({"status": "ok"})


@require_GET
def readiness(request):
    """Readiness probe: required backing services are reachable."""
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except OperationalError:
        return JsonResponse({"status": "unavailable", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ready", "database": "available"})


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
def api_root(request):
    """Return API identity and links for client developers."""
    return Response(
        {
            "name": "Car Sharing API",
            "version": "v1",
            "schema": request.build_absolute_uri("/api/v1/schema/"),
            "documentation": request.build_absolute_uri("/api/v1/docs/"),
        }
    )

