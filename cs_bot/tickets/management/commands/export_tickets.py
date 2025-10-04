from django.core.management.base import BaseCommand
from tickets.models import Ticket
import csv, sys

class Command(BaseCommand):
    help = "Export tickets to CSV (stdout)."

    def add_arguments(self, parser):
        parser.add_argument("--status", default=None)

    def handle(self, *args, **opts):
        qs = Ticket.objects.all()
        if opts["status"]:
            qs = qs.filter(status=opts["status"])
        w = csv.writer(sys.stdout)
        w.writerow(["id","email","subject","category","priority","status","created_at"])
        for t in qs.iterator():
            w.writerow([t.id, t.email, t.subject, getattr(t.category, "name", ""), t.priority, t.status, t.created_at.isoformat()])
