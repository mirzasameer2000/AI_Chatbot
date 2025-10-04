from django.contrib import admin
from .models_multitenancy import Tenant, ExternalUser

@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("slug", "name", "is_active", "rate_hour")
    search_fields = ("slug", "name")

@admin.register(ExternalUser)
class ExternalUserAdmin(admin.ModelAdmin):
    list_display = ("tenant", "external_user_id", "email", "display_name", "created_at")
    search_fields = ("external_user_id", "email", "display_name")
