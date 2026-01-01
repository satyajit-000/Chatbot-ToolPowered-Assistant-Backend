from rest_framework import serializers
from .models import ChatRoom, ChatMessage
from chatbot.services import get_chat_history

class ChatMessageSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(
        source="get_role_display",
        read_only=True
    )

    class Meta:
        model = ChatMessage
        fields = [
            "id",
            "chatroom",
            "role",
            "role_display",
            "content",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ChatRoomSerializer(serializers.ModelSerializer):
    # messages = ChatMessageSerializer(many=True, read_only=True)
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = ['id', 'user', 'title', 'created_at', 'message_count']
    
    def get_message_count(self, obj):
        # Get user from request context
        user = self.context['request'].user
        # Fetch history from chatbot state
        history = get_chat_history(str(obj.id), user.id)
        return len(history)



