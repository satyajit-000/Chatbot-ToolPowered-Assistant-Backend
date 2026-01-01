import uuid
from django.conf import settings
from django.db import models
from .managers import ChatMessageManager

class ChatRoom(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=120, blank=True)
    state = models.JSONField(blank=True, null=True, default=dict)  # <-- add this field
    versions = models.JSONField(default=dict, blank=True)  # ✅ REQUIRED
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or str(self.id)


class ChatMessage(models.Model):
    ROLE_CHOICES = (
        ("user", "User"),
        ("assistant", "Assistant"),
        ("tool", "Tool"),
    )

    chatroom = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    objects = ChatMessageManager()  # Default manager filters out deleted messages
    all_objects = models.Manager()  # Access all messages including deleted

    class Meta:
        ordering = ["created_at"]
