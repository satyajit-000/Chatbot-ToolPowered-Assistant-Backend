from django.urls import path
from .views import ChatResponseView, ChatStreamView, ChatHistoryView

urlpatterns = [
    path("send/", ChatResponseView.as_view(), name="chat_send"),
    path("stream/", ChatStreamView.as_view(), name="chat_stream"),
    path("history/<str:thread_id>/", ChatHistoryView.as_view(), name="chat_history"),
]
