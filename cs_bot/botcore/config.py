import os
from django.conf import settings


DISCORD_WEBHOOK_URL = os.getenv('DISCORD_WEBHOOK_URL', '')
FROM_EMAIL = getattr(settings, 'FROM_EMAIL', 'no-reply@aijogasz.local')