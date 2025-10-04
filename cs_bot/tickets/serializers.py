from rest_framework import serializers
from .models import Ticket, TicketMessage, Category


# Allowed sources for intake (feel free to extend)
SOURCE_CHOICES = ('web', 'discord', 'email', 'api')
MAX_LEN = 5000

class TicketCreateSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    subject = serializers.CharField(required=False, allow_blank=True)
    message = serializers.CharField(max_length=MAX_LEN)

    provider = serializers.CharField(required=False, allow_blank=True)
    model = serializers.CharField(required=False, allow_blank=True)
    openai_api_key = serializers.CharField(required=False, allow_blank=True)
    gemini_api_key = serializers.CharField(required=False, allow_blank=True)
    source = serializers.CharField(required=False, allow_blank=True, default="web")
    
    def validate(self, attrs):
        # normalize legacy "model" -> provider
        model_val = (attrs.get('model') or '').strip().lower()
        if 'provider' not in attrs or not attrs['provider']:
            if model_val in ('openai', 'gemini'):
                attrs['provider'] = model_val
            else:
                attrs['provider'] = 'openai'  # default

        # basic message sanity
        msg = (attrs.get('message') or '').strip()
        if len(msg) < 3 or len(msg) > MAX_LEN:
            raise serializers.ValidationError({'message': f'Message length must be 3..{MAX_LEN} chars.'})
        attrs['message'] = msg

        # default source if anything odd comes in
        src = (attrs.get('source') or 'web').lower()
        attrs['source'] = src if src in SOURCE_CHOICES else 'web'

        return attrs


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'keywords']


class TicketMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketMessage
        fields = ['id', 'ticket', 'sender', 'text', 'created_at']
        read_only_fields = ['id', 'created_at']


class TicketSerializer(serializers.ModelSerializer):
    # show category details nicely (read-only)
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Ticket
        fields = [
            'id', 'email', 'subject', 'message', 'source', 'category',
            'priority', 'status', 'auto_reply', 'created_at', 'updated_at', 'resolved_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'resolved_at']
