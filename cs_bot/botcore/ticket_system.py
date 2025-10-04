import logging
from django.db import transaction
from tickets.models import Ticket, TicketMessage, TicketLog
from .prefilter import match_common_solution
from .categorizer import categorize
from .alerts import discord_notify, email_user


logger = logging.getLogger('cs_bot')




def auto_priority(text: str) -> str:
    t = text.lower()
    urgent_words = ['urgent', 'immediately', 'asap', 'down', 'not working', 'blocked']
    high_words = ['error', 'failed', 'cannot', "can't", 'issue']
    if any(w in t for w in urgent_words):
        return 'URGENT'
    if any(w in t for w in high_words):
        return 'HIGH'
    return 'NORMAL'


def llm_stub_reply(_text: str, _model: str) -> str:

    return ''


@transaction.atomic
def run_intake_pipeline(email: str, message: str, subject: str = '', source: str = 'web', llm_model: str = ''):
    # 1) Pre-filter common solutions
    common = match_common_solution(message)


    # 2) Categorize
    category = categorize(message)


    # 3) Priority
    priority = auto_priority(message)

    # 4) Create ticket
    ticket = Ticket.objects.create(
    email=email,
    subject=subject,
    message=message,
    source=source,
    category=category,
    priority=priority,
    auto_reply=bool(common),
    )


    TicketMessage.objects.create(ticket=ticket, sender='user', text=message)


    reply_text = ''
    if common:
        reply_text = common['reply']
        TicketMessage.objects.create(ticket=ticket, sender='bot', text=reply_text)
        TicketLog.objects.create(ticket=ticket, event='AUTO_REPLY', meta={'category': common['category']})
    else:
        llm = llm_stub_reply(message, llm_model)
    if llm:
        reply_text = llm
        TicketMessage.objects.create(ticket=ticket, sender='bot', text=reply_text)
        TicketLog.objects.create(ticket=ticket, event='LLM_REPLY')


    # 5) Alerts
    discord_notify(f"New ticket #{ticket.id} ({ticket.priority}) from {email}. Category: {category or 'Uncategorized'}")
    email_user(email, subject or 'Ticket received', f"We received your request. Ticket #{ticket.id}. We\n\n{reply_text}")


    logger.info('Ticket %s created (priority=%s, category=%s)', ticket.id, priority, category)


    return ticket, {
        'auto_reply': bool(reply_text),
        'reply_text': reply_text,
        'category': category.name if category else None,
    }