from django.contrib import admin
from .models import ChatRoom, ChatMessage


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ("id", "user__username", "title", "created_at")
    search_fields = ("title", "user__username")
    list_filter = ("created_at",)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("chatroom", "role", "created_at")
    list_filter = ("role", "created_at")
