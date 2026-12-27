from rest_framework import serializers
from rest_framework.reverse import reverse

from .models import Conversation, Message

MAX_MESSAGE_CHARS = 4000


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "citations", "created_at"]
        read_only_fields = ["role", "citations", "created_at"]
        extra_kwargs = {"content": {"max_length": MAX_MESSAGE_CHARS}}


class ConversationSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="conversation-detail")
    messages_url = serializers.SerializerMethodField()
    message_count = serializers.IntegerField(read_only=True)
    first_message = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = Conversation
        fields = [
            "id",
            "url",
            "title",
            "created_at",
            "message_count",
            "messages_url",
            "first_message",
        ]
        read_only_fields = ["created_at"]

    def get_messages_url(self, obj: Conversation) -> str:
        return reverse(
            "message-list",
            kwargs={"conversation_pk": obj.pk},
            request=self.context["request"],
        )

    def create(self, validated_data: dict) -> Conversation:
        first = validated_data.pop("first_message", "").strip()
        conversation = Conversation.objects.create(**validated_data)
        if first:
            conversation.messages.create(role=Message.Role.USER, content=first)
        conversation.message_count = 1 if first else 0
        return conversation


class ConversationDetailSerializer(ConversationSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta(ConversationSerializer.Meta):
        fields = ConversationSerializer.Meta.fields + ["messages"]
