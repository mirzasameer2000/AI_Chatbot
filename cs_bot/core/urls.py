from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.conf import settings
from django.conf.urls.static import static

from .views_embed import embed, create_session, post_message, list_messages
from tickets import views as ticket_views  # for /health alias

urlpatterns = [
    path('admin/', admin.site.urls),

    # API (tickets app)
    path('api/', include('tickets.urls')),

    # Docs
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='docs'),

    # Test consoles
    path('', TemplateView.as_view(template_name='test.html'), name='test'),
    path('analytics/', TemplateView.as_view(template_name='analytics.html'), name='analytics'),

    # Embeddable widget + API (now with trailing slashes)
    path('embed/', embed, name='embed'),
    path('v1/sessions/', create_session),
    path('v1/messages/', post_message),
    path('v1/messages/list/', list_messages),

    # Root health alias (your tickets app already exposes /api/health/)
    path('health/', ticket_views.health, name='health'),
]

# Dev-only extras
if settings.DEBUG:
    from core.views_debug import mint_debug_token
    urlpatterns += [
        path('debug/mint-token/', mint_debug_token),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
