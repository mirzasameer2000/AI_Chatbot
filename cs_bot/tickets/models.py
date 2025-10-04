from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, db_index=True)
    keywords = models.TextField(blank=True, help_text='Comma-separated keywords')

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Ticket(models.Model):
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        NORMAL = 'NORMAL', 'Normal'
        HIGH = 'HIGH', 'High'
        URGENT = 'URGENT', 'Urgent'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In progress'
        RESOLVED = 'RESOLVED', 'Resolved'
        CLOSED = 'CLOSED', 'Closed'

    email = models.EmailField(blank=True, null=True)  # optional -> supports discord/anonymous
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    source = models.CharField(max_length=20, default='web')
    category = models.ForeignKey(Category, null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name='tickets')
    priority = models.CharField(max_length=10, choices=Priority.choices,
                                default=Priority.NORMAL, db_index=True)
    status = models.CharField(max_length=15, choices=Status.choices,
                              default=Status.OPEN, db_index=True)
    auto_reply = models.BooleanField(default=False)   # keep for analytics
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(blank=True, null=True)
    tenant = models.ForeignKey("core.Tenant", on_delete=models.CASCADE, null=True, blank=True)
    external_user = models.ForeignKey(
        "core.ExternalUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets",
    )
    external_ref = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Host app user id for quick lookups"
    )

    class Meta:
        ordering = ('-created_at',)
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['priority']),
            models.Index(fields=['created_at']),
            models.Index(fields=['category']),
            models.Index(fields=['external_ref']),
        ]

    def __str__(self):
        return f"#{self.id} {self.subject or self.message[:40]}"


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='messages')
    sender = models.CharField(max_length=20, default='user')  # user|bot|agent
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('created_at',)
        indexes = [models.Index(fields=['ticket', 'created_at'])]


class TicketLog(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='logs')
    event = models.CharField(max_length=100)
    meta = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)
        indexes = [models.Index(fields=['ticket', 'created_at'])]

class TicketAttachment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to="attachments/%Y/%m/%d")
    uploaded_at = models.DateTimeField(auto_now_add=True)