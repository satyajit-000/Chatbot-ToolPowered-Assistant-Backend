from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied

from .models import ChatRoom, ChatMessage
from .serializers import ChatRoomSerializer, ChatMessageSerializer
from .service import ChatService
from .permissions import IsMessageOwnerOrStaff, IsStaffOrSuperUserOnly


from core.responses import api_response
from core.viewsets import BaseModelViewSet

from drf_spectacular.utils import extend_schema, OpenApiResponse


class ChatRoomViewSet(BaseModelViewSet):
    serializer_class = ChatRoomSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Skip filtering for schema generation
        if getattr(self, 'swagger_fake_view', False):
            return ChatRoom.objects.none()
        return ChatRoom.objects.filter(user=self.request.user)

class ChatMessageViewSet(BaseModelViewSet):
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return ChatMessage.objects.none()
        return ChatMessage.objects.filter(
            chatroom__user=self.request.user,
            is_deleted=False
        )
    
    def get_permissions(self):
        if self.action == "destroy":
            return [IsStaffOrSuperUserOnly()]
        elif self.action in {"update", "partial_update"}:
            return [IsMessageOwnerOrStaff()]
        return super().get_permissions()


    def destroy(self, request, *args, **kwargs):
        if getattr(self, 'swagger_fake_view', False):
            return api_response(
                error=False,
                message="Swagger dummy delete",
                status_code=status.HTTP_204_NO_CONTENT,
                data=None
            )
        instance = self.get_object()
        if instance.is_deleted:
            return api_response(
                error=True,
                message="Message already deleted",
                status_code=status.HTTP_400_BAD_REQUEST,
                data=None,
            )

        instance.is_deleted = True
        instance.save(update_fields=["is_deleted"])

        return api_response(
            error=False,
            message="Message soft-deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT,
            data=None,
        )


    def perform_create(self, serializer):
        if getattr(self, 'swagger_fake_view', False):
            return  # skip validation for schema generation

        chatroom = serializer.validated_data["chatroom"]
        if chatroom.user != self.request.user:
            raise PermissionDenied("Invalid chatroom")
        serializer.save()


    # ---------------- Custom Action ----------------

    @action(detail=False, methods=["get"], url_path="history")
    def chat_history(self, request):
        if getattr(self, 'swagger_fake_view', False):
            return api_response(
                error=False,
                message="Swagger dummy history",
                status_code=status.HTTP_200_OK,
                data=[]
            )

        thread_id = request.query_params.get("thread_id")
        if not thread_id:
            return api_response(
                error=True,
                status_code=status.HTTP_400_BAD_REQUEST,
                message="Thread_id is required",
                data=None
            )

        # Optional: limit parameter, default to last 50 messages
        try:
            limit = int(request.query_params.get("limit", 50))
            if limit <= 0:
                raise ValueError
        except (ValueError, TypeError):
            limit = 50

        # Optional: offset parameter for pagination
        try:
            offset = int(request.query_params.get("offset", 0))
            if offset < 0:
                raise ValueError
        except (ValueError, TypeError):
            offset = 0

        # Query last messages using LIMIT & OFFSET in SQL
        messages_qs = ChatMessage.objects.filter(
            chatroom__id=thread_id,
            chatroom__user=request.user,
            is_deleted=False
        ).order_by('-created_at')[offset:offset+limit]  # SQL LIMIT OFFSET

        # Reverse to show in chronological order
        messages_qs = reversed(messages_qs)

        serialized = self.get_serializer(messages_qs, many=True).data
        return api_response(
            error=False,
            message="Chat history fetched",
            status_code=status.HTTP_200_OK,
            data=serialized
    )


class ChatEndpoint(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "message": {"type": "string"},
                    "thread_id": {"type": "string"},
                    "limit": {"type": "integer", "description": "Number of messages to fetch"},
                    "offset": {"type": "integer", "description": "Offset for messages, useful for pagination"},
                },
                "required": ["message"],  # thread_id is optional for first chat
            }
        },
        responses={
            200: OpenApiResponse(description="Message sent successfully"),
            400: OpenApiResponse(description="Validation error"),
            401: OpenApiResponse(description="Unauthorized"),
            403: OpenApiResponse(description="Invalid or unauthorized thread"),
        },
        tags=["chat"],
        summary="Chat with optional pagination",
        description="Send a message and fetch chat history with optional limit and offset"
    )
    def post(self, request):
        user = request.user
        message = request.data.get("message")
        thread_id = request.data.get("thread_id")  # may be None for first chat
        limit = request.data.get("limit")  # optional
        offset = request.data.get("offset", 0)  # optional, default 0

        if not message:
            return api_response(
                error=True, 
                status_code=status.HTTP_400_BAD_REQUEST, 
                message="Message is required", 
                data=None
            )

        # If no thread_id provided, create a new chatroom
        if not thread_id:
            chatroom = ChatRoom.objects.create(user=user, title=f"{user.username}'s Chat")
            thread_id = str(chatroom.id)
        else:
            try:
                chatroom = ChatRoom.objects.get(id=thread_id, user=user)
            except ChatRoom.DoesNotExist:
                return api_response(
                    error=True,
                    status_code=status.HTTP_403_FORBIDDEN,
                    message="Invalid or unauthorized thread",
                    data=None
                )

        # Save user message
        user_message = ChatMessage.objects.create(chatroom=chatroom, role="user", content=message)

        # Generate assistant response
        assistant_response = ChatService.run_chat(message, thread_id, user.id)

        # Save assistant message
        assistant_message = ChatMessage.objects.create(chatroom=chatroom, role="assistant", content=assistant_response)

        # Fetch messages with limit and offset
        messages_qs = ChatMessage.objects.filter(chatroom=chatroom, is_deleted=False).order_by('-created_at')
        
        if isinstance(offset, int) and isinstance(limit, int):
            messages_qs = messages_qs[offset:offset + limit]
        elif isinstance(limit, int):
            messages_qs = messages_qs[:limit]

        # Reorder messages ascending for UI
        messages_qs = reversed(messages_qs)

        serialized_messages = [
            {
                "role": msg.role,
                "message_id": msg.id,
                "content": msg.content,
                "timestamp": msg.created_at,
            }
            for msg in messages_qs
        ]

        return api_response(
            error=False,
            status_code=status.HTTP_200_OK,
            message="Message sent",
            data={
                "thread_id": thread_id,
                "messages": serialized_messages,
            },
        )
