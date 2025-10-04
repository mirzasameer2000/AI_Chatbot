from django.http import JsonResponse, HttpResponseForbidden
from django.conf import settings
from core.models_multitenancy import Tenant
import jwt, time

def mint_debug_token(request):
    if not settings.DEBUG: return HttpResponseForbidden("DEBUG only")
    tenant = Tenant.objects.get(slug=getattr(settings, "DEFAULT_TENANT_SLUG", "public"))
    token = jwt.encode({
        "iss": "csbot-debug",
        "sub": "debug-user-1",
        "tenant": tenant.slug,
        "email": "debug@example.com",
        "name": "Debug User",
        "exp": int(time.time()) + 3600
    }, tenant.signing_secret, algorithm="HS256")
    return JsonResponse({"token": token})
