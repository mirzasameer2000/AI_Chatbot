from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Ticket

@receiver(pre_save, sender=Ticket)
def set_resolved_at(sender, instance: Ticket, **kwargs):
    if not instance.pk:
        return
    old = Ticket.objects.filter(pk=instance.pk).values("status","resolved_at").first()
    if not old:
        return
    if old["status"] != instance.status and instance.status in (Ticket.Status.RESOLVED, Ticket.Status.CLOSED):
        instance.resolved_at = instance.resolved_at or timezone.now()
