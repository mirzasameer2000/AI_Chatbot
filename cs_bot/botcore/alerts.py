import logging
import requests
from requests.adapters import HTTPAdapter, Retry
from django.core.mail import EmailMultiAlternatives
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger('cs_bot')

_session = requests.Session()
_session.mount("https://", HTTPAdapter(max_retries=Retry(
    total=3, backoff_factor=0.4, status_forcelist=(429, 500, 502, 503, 504)
)))

def discord_notify(message: str) -> None:
    url = getattr(settings, 'DISCORD_WEBHOOK_URL', '')
    if not url:
        logger.info("Discord webhook not configured.")
        return
    try:
        requests.post(url, json={'content': message}, timeout=10)
    except Exception as e:
        logger.exception("Discord notify failed: %s", e)

def email_user(to_email: str, subject: str, body_text: str, html: str | None = None) -> None:
    try:
        msg = EmailMultiAlternatives(subject, body_text, getattr(settings,'DEFAULT_FROM_EMAIL','noreply@example.com'), [to_email])
        if html:
            msg.attach_alternative(html, "text/html")
        msg.send()
    except Exception as e:
        logger.exception("Email sending failed: %s", e)

