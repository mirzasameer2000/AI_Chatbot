import logging
from pathlib import Path
from datetime import timedelta

from django.conf import settings
from django.db import transaction, models
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from .throttles import IngestApiKeyThrottle
from rest_framework import status

from .serializers import TicketCreateSerializer, TicketSerializer
from .email_templates import render_auto_reply
from .permissions import HasIngestApiKey
from .models import Ticket, TicketMessage, Category
from botcore.prefilter import prefilter
from botcore.categorizer import categorize
from botcore.alerts import discord_notify, email_user
from botcore.llm.router import generate_text

logger = logging.getLogger('cs_bot')
SOLUTIONS_PATH = Path(settings.BASE_DIR) / 'data' / 'solutions.json'


@api_view(['POST'])
@permission_classes([HasIngestApiKey])
@throttle_classes([IngestApiKeyThrottle])
@transaction.atomic
def ingest(request):
    """
    Intake endpoint:
    - Finds canned replies (prefilter)
    - Categorizes
    - LLM fallback (OpenAI / Gemini) when needed
    - Persists ticket + messages
    - Sends optional alerts (Discord, email)
    """
    ser = TicketCreateSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    data = ser.validated_data

    email = data.get('email')
    subject = data.get('subject', '')
    message = data['message']

    provider = (request.data.get('provider') or getattr(settings, 'LLM_PROVIDER_DEFAULT', 'mock')).lower()
    model = request.data.get('model') or getattr(settings, 'LLM_MODEL_DEFAULT', 'local-rule')
    openai_key = request.data.get('openai_api_key', '')
    gemini_key = request.data.get('gemini_api_key', '')
    source = data.get('source') or request.data.get('source', 'web')

    if provider not in ('mock', 'openai', 'gemini'):
        provider = 'mock'

    # 1) canned solution check
    reply_text, category_name = prefilter(message, SOLUTIONS_PATH)

    # 2) categorization
    category = None
    category_name = category_name or categorize(message)
    if category_name:
        category, _ = Category.objects.get_or_create(name=category_name)

    # 3) LLM fallback draft
    if not reply_text:
        try:
            prompt = (
                "You are a customer support assistant. Draft a short, friendly first response. "
                "If the user asks for password reset or billing help, provide a brief checklist. "
                "Keep it under 90 words.\n\nUser message:\n" + message
            )

            llm_input = message if provider == 'mock' else prompt

            reply_text = generate_text(
            prompt=llm_input,
            provider=provider,
            model=model,
            openai_key=openai_key,
            gemini_key=gemini_key,
        )
        except Exception as e:
            logger.exception("LLM generation failed: %s", e)
            reply_text = ""

    reply_text = reply_text[:700].strip()

    # 4) priority detection
    priority = Ticket.Priority.NORMAL
    msg_l = message.lower()
    if any(k in msg_l for k in ('urgent', 'asap', 'immediately', 'down', 'critical')):
        priority = Ticket.Priority.URGENT
    elif any(k in msg_l for k in ('fail', 'error', 'cannot', "can't", 'can’t')):
        priority = Ticket.Priority.HIGH

    # 5) persist ticket + messages
    ticket = Ticket.objects.create(
        email=email or None,
        subject=subject,
        message=message,
        source=source,
        category=category,
        priority=priority,
        auto_reply=bool(reply_text),
    )
    TicketMessage.objects.create(ticket=ticket, sender='user', text=message)
    if reply_text:
        TicketMessage.objects.create(ticket=ticket, sender='bot', text=reply_text)

    logger.info(
        "Ticket created",
        extra={
            "request_id": getattr(request, "request_id", None),
            "ticket_id": ticket.id,
            "source": source,
            "provider": provider,   # ✅ instead of re-reading from data/model
            "priority": ticket.priority,
            "category": (category_name or "Uncategorized"),
            "auto_reply": bool(reply_text),
        },
    )

    # 6) alerts/integrations (no-ops if not configured)
    discord_notify(
        f"New ticket #{ticket.id} ({ticket.priority}) from {email or 'anonymous'} "
        f"- Category: {category_name or 'Uncategorized'}"
    )
    if email and reply_text:
        html = render_auto_reply(ticket, reply_text)
        email_user(email, subject or f"Ticket #{ticket.id} received", reply_text, html=html)

    return Response({
        'ticket': TicketSerializer(ticket).data,
        'auto_reply': bool(reply_text),
        'reply_text': reply_text,
        'category': category_name,
        'priority': ticket.priority,
    }, status=status.HTTP_201_CREATED)

@api_view(['GET'])
def analytics_summary(request):
    """
    Optional query param: ?days=30 to filter recent tickets.
    """
    qs = Ticket.objects.all()

    days = request.query_params.get('days')
    if days and days.isdigit():
        from django.utils import timezone
        qs = qs.filter(created_at__gte=timezone.now() - timedelta(days=int(days)))

    by_cat = dict(qs.values('category__name')
                    .annotate(c=models.Count('id'))
                    .values_list('category__name', 'c'))
    by_cat = {k or 'Uncategorized': v for k, v in by_cat.items()}

    data = {
        'total': qs.count(),
        'open': qs.filter(status=Ticket.Status.OPEN).count(),
        'by_priority': dict(qs.values_list('priority').annotate(c=models.Count('id')).values_list('priority', 'c')),
        'by_category': by_cat,
        'by_source': dict(qs.values_list('source').annotate(c=models.Count('id')).values_list('source', 'c')),
    }
    return Response(data)

@api_view(['GET'])
def health(_request):
    return Response({"ok": True})
