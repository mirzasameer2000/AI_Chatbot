from datetime import timedelta
from django.views.decorators.clickjacking import xframe_options_exempt
from django.shortcuts import render
from django.conf import settings
from django.db import transaction, models

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from tickets.models import Ticket, TicketMessage, Category
from tickets.serializers import TicketSerializer
from tickets.email_templates import render_auto_reply
from botcore.prefilter import prefilter
from botcore.categorizer import categorize
from botcore.alerts import discord_notify, email_user
from botcore.llm.router import generate_text

# ---------- IFRAME ----------
@xframe_options_exempt
def embed(request):
    """Small HTML client loaded inside the widget iframe."""
    return render(request, "embed.html")

# ---------- API: session/messages ----------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_session(request):
    # You can persist ChatSession later; here we just return something deterministic
    return Response(
        {"session_id": f"sess-{request.external_user.id}", "tenant": request.tenant.slug},
        status=201,
    )

@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def post_message(request):
    """
    Entry point used by the widget. Auth: Bearer JWT (ExternalJWTAuthentication).
    Creates a ticket and (optionally) drafts an auto-reply using the chosen provider.
    """
    message = (request.data.get("message") or "").strip()
    subject = request.data.get("subject", "")[:200]
    provider = (request.data.get("provider") or getattr(settings, "LLM_PROVIDER_DEFAULT", "mock")).lower()
    model = request.data.get("model") or getattr(settings, "LLM_MODEL_DEFAULT", "local-rule")
    openai_key = request.data.get("openai_api_key", "")
    gemini_key = request.data.get("gemini_api_key", "")
    source = "widget"

    if not message:
        return Response({"detail": "message is required"}, status=400)

    # 1) Known solutions
    reply_text, category_name = prefilter(message, (settings.BASE_DIR / "data" / "solutions.json"))

    # 2) Category (fallback)
    category_name = category_name or categorize(message)
    category = None
    if category_name:
        category, _ = Category.objects.get_or_create(name=category_name)

    # 3) LLM fallback (respects LLM_ENABLED and provider/model; mock works with no keys)
    if not reply_text:
        prompt = (
            "You are a helpful customer support assistant. Draft a short, friendly first response. "
            "If the user asks for password reset or billing help, provide a brief checklist. "
            "Keep it under 90 words.\n\nUser message:\n" + message
        )
        reply_text = generate_text(
            prompt=prompt,
            provider=provider,
            model=model,
            openai_key=openai_key,
            gemini_key=gemini_key,
        )

    reply_text = (reply_text or "")[:700].strip()

    # 4) Priority heuristics
    priority = Ticket.Priority.NORMAL
    msg_l = message.lower()
    if any(k in msg_l for k in ("urgent", "asap", "immediately", "down", "critical")):
        priority = Ticket.Priority.URGENT
    elif any(k in msg_l for k in ("fail", "error", "cannot", "can't", "can’t")):
        priority = Ticket.Priority.HIGH

    # 5) Persist
    ticket = Ticket.objects.create(
        tenant=request.tenant,
        external_user=request.external_user,
        external_ref=request.external_user.external_user_id,  # if you added this field
        email=request.external_user.email or None,
        subject=subject,
        message=message,
        source=source,
        category=category,
        priority=priority,
        auto_reply=bool(reply_text),
    )
    TicketMessage.objects.create(ticket=ticket, sender="user", text=message)
    if reply_text:
        TicketMessage.objects.create(ticket=ticket, sender="bot", text=reply_text)

    # 6) Notify
    discord_notify(f"[{request.tenant.slug}] New ticket #{ticket.id} ({ticket.priority}) - {category_name or 'Uncategorized'}")
    if request.external_user.email and reply_text and getattr(settings, "ENABLE_EMAIL_CONFIRMATION", True):
        html = render_auto_reply(ticket, reply_text)
        email_user(request.external_user.email, subject or f"Ticket #{ticket.id} received", reply_text, html=html)

    return Response(
        {"ticket": TicketSerializer(ticket).data, "auto_reply": bool(reply_text), "auto_reply_text": reply_text},
        status=status.HTTP_201_CREATED,
    )

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_messages(request):
    """Return recent tickets for this external user (simple transcript substitute)."""
    qs = Ticket.objects.filter(tenant=request.tenant, external_user=request.external_user).order_by("-id")[:20]
    return Response(
        [{"id": t.id, "subject": t.subject, "category": getattr(t.category, "name", None),
          "priority": t.priority, "created_at": t.created_at} for t in qs]
    )
