from django.core.management.base import BaseCommand
from django.conf import settings
from core.models_multitenancy import Tenant
import secrets, jwt, time

class Command(BaseCommand):
    help = "Create/ensure a default tenant and print a demo JWT for testing the widget."

    def handle(self, *args, **kwargs):
        slug = getattr(settings, "DEFAULT_TENANT_SLUG", "public")
        secret = getattr(settings, "DEFAULT_TENANT_SIGNING_SECRET", "") or secrets.token_urlsafe(32)

        tenant, created = Tenant.objects.get_or_create(slug=slug, defaults={
            "name": slug.capitalize(),
            "signing_secret": secret,
            "is_active": True,
        })
        if not created and not tenant.signing_secret:
            tenant.signing_secret = secret
            tenant.save()

        token = jwt.encode({
            "iss": "csbot-demo",
            "sub": "demo-user-1",
            "tenant": tenant.slug,
            "email": "demo@example.com",
            "name": "Demo User",
            "exp": int(time.time()) + 60*60  # 1 hour
        }, tenant.signing_secret, algorithm="HS256")

        self.stdout.write(self.style.SUCCESS("Tenant: %s" % tenant.slug))
        self.stdout.write(self.style.SUCCESS("Signing secret (store securely): %s" % tenant.signing_secret))
        self.stdout.write(self.style.SUCCESS("Demo JWT (paste into widget init):"))
        self.stdout.write(token)
