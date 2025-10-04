from django.db import models

class Tenant(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)  # e.g., "public", "acme"
    is_active = models.BooleanField(default=True)
    signing_secret = models.CharField(max_length=200)  # JWT HS256 secret
    webhook_url = models.URLField(blank=True)          # optional: host event sink
    rate_hour = models.IntegerField(default=500)       # per-tenant rate limits

    def __str__(self):
        return self.slug

class ExternalUser(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    external_user_id = models.CharField(max_length=255)  # host app user id
    email = models.EmailField(blank=True)
    display_name = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "external_user_id")

    def __str__(self):
        return f"{self.tenant.slug}:{self.external_user_id}"
