from django.contrib import admin
from .models import Ticket, TicketMessage, Category, TicketLog


@admin.action(description="Mark selected tickets RESOLVED")
def mark_resolved(modeladmin, request, queryset):
    queryset.update(status=Ticket.Status.RESOLVED)

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('id','email','category','priority','status','created_at')
    list_filter = ('priority','status','category','source')
    search_fields = ('email','subject','message')
    actions = [mark_resolved]

admin.site.register(TicketMessage)
admin.site.register(Category)
admin.site.register(TicketLog)