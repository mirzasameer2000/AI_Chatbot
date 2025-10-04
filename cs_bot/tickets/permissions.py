import hmac
from rest_framework.permissions import BasePermission
from django.conf import settings

class HasIngestApiKey(BasePermission):
    def has_permission(self, request, view):
        provided = (request.headers.get("X-API-Key") or request.query_params.get("api_key") or "").strip()
        expected = getattr(settings, "INGEST_API_KEY", "")
        return bool(expected) and hmac.compare_digest(provided, expected)
