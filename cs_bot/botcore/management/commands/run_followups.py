from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from tickets.models import Ticket
from botcore.alerts import discord_notify, email_user


class Command(BaseCommand):
    help = 'Send reminders for tickets that are still open after 48 hours.'


    def handle(self, *args, **kwargs):
        cutoff = timezone.now() - timedelta(hours=48)
        qs = Ticket.objects.filter(status='OPEN', created_at__lt=cutoff)
        for t in qs:
            discord_notify(f"Reminder: Ticket #{t.id} still OPEN (created {t.created_at:%Y-%m-%d}).")
            email_user(t.email, f"Reminder about ticket #{t.id}", "We are still on it – thanks for your patience.")
            self.stdout.write(self.style.SUCCESS(f"Reminded ticket {t.id}"))

