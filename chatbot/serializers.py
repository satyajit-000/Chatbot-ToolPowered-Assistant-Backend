from rest_framework import serializers

class ChatMessageSerializer(serializers.Serializer):
    role = serializers.CharField()
    content = serializers.CharField()
    id = serializers.CharField()
    # tool_calls = serializers.CharField()

class SendMessageSerializer(serializers.Serializer):
    message = serializers.CharField()
    thread_id = serializers.CharField(required=False, allow_null=True, allow_blank=True)
