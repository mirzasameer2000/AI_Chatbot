# core/auth.py
import jwt
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework import exceptions

class ExternalJWTAuthentication(BaseAuthentication):
    keyword = b"bearer"  # case-insensitive compare

    def authenticate(self, request):
        auth = get_authorization_header(request).split()
        if not auth or auth[0].lower() != self.keyword:
            return None  # let other auth classes try

        if len(auth) == 1:
            raise exceptions.AuthenticationFailed("Invalid Authorization header")

        token = auth[1].decode("utf-8")

        # 👇 lazy imports to avoid AppRegistryNotReady at settings import time
        from .models_multitenancy import Tenant, ExternalUser

        try:
            # read tenant without verifying signature to find the correct secret
            unverified = jwt.decode(token, options={"verify_signature": False})
            tenant_slug = unverified.get("tenant")
            if not tenant_slug:
                raise exceptions.AuthenticationFailed("Missing 'tenant' claim")

            tenant = Tenant.objects.get(slug=tenant_slug, is_active=True)

            payload = jwt.decode(
                token,
                key=tenant.signing_secret,
                algorithms=["HS256"],
                options={"require": ["sub", "exp", "tenant"]},
            )
        except Tenant.DoesNotExist:
            raise exceptions.AuthenticationFailed("Invalid tenant")
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed("Token expired")
        except Exception as e:
            raise exceptions.AuthenticationFailed(f"Invalid token: {e}")

        ext_id = str(payload["sub"])
        user, _ = ExternalUser.objects.get_or_create(
            tenant=tenant,
            external_user_id=ext_id,
            defaults={"email": payload.get("email", ""), "display_name": payload.get("name", "")},
        )

        # attach context for downstream code
        request.tenant = tenant
        request.external_user = user

        # make DRF's IsAuthenticated happy
        setattr(user, "is_authenticated", True)
        setattr(user, "is_anonymous", False)


        return (user, None)
