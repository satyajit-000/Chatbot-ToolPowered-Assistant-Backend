from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from django.http import StreamingHttpResponse
from rest_framework import status
from .services import get_chat_response, get_chat_stream, get_chat_history
from .serializers import SendMessageSerializer, ChatMessageSerializer
from chat.models import ChatRoom
from core.responses import api_response
from langchain_core.messages import ToolMessage
import uuid, json

# Helper to ensure ChatRoom exists
def ensure_chatroom(thread_id: str, user_id: int):
    if not thread_id:
        thread_id = str(uuid.uuid4())
    room, _ = ChatRoom.objects.get_or_create(
        id=thread_id, 
        user_id=user_id,
        defaults={
            "state": {},
            "versions": {"v": 0},  # ✅ REQUIRED
        },
        )
    if not room.versions:
        room.versions = {"v": 0}
        room.save(update_fields=["versions"])
    return room

# Synchronous single response
class ChatResponseView(APIView):
    @extend_schema(
        request=SendMessageSerializer,
        responses={200: {"type": "object"}},
        description="Send a message to chatbot and get single response",
        summary="Send Chat Message"
    )
    def post(self, request):
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data['message']
        thread_id = serializer.validated_data.get('thread_id')
        user_id = request.user.id 

        room = ensure_chatroom(thread_id, user_id)
        thread_id = room.id

        msg = get_chat_response(user_message, thread_id, user_id)

        return api_response(
            error=False,
            status_code=status.HTTP_200_OK,
            data={
                "thread_id": thread_id, 
                "assistant_message": msg.content,
                "id": msg.id, 
                "title": ChatRoom.objects.get(id=thread_id).title or None
            },
            message="Message sent successfully"
        )


# Streaming response (using DRF + generator)
class ChatStreamView(APIView):
    @extend_schema(
        request=SendMessageSerializer,
        responses={200: {"type": "object"}},
        description="Stream chatbot response in real-time",
        summary="Stream Chat Message"
    )
    def post(self, request):
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data['message']
        thread_id = serializer.validated_data.get('thread_id')
        user_id = request.user.id 

        room = ensure_chatroom(thread_id, user_id)
        thread_id = room.id

        def stream_generator():
            for chunk in get_chat_stream(user_message, thread_id, user_id):
                message_chunk, metadata = chunk
                tool_name, is_tool_message = None, False
                i = 0
                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk, 'name', 'tool')
                    i == 0 and print(message_chunk, metadata)
                    i += 1
                    is_tool_message = True
                payload = {
                    "error": False,
                    "status": status.HTTP_206_PARTIAL_CONTENT,
                    "message": "streaming",
                    "responseData": {
                        "assistant_message":message_chunk.content,
                        "id": message_chunk.id,
                        "thread_id": str(thread_id),
                        "tool_name": tool_name,
                        "is_tool_message": is_tool_message,
                        "chat_node": metadata.get('langgraph_node'),
                        "title": ChatRoom.objects.get(id=thread_id).title or None
                    },
                }
                yield json.dumps(payload) + "\n"  # NDJSON: one JSON object per line

            # Final chunk to indicate end of stream
            yield json.dumps({
                "error": False,
                "status": status.HTTP_200_OK,
                "message": "streaming completed",
                "responseData": {
                    "assistant_message": "",
                    "thread_id": str(thread_id),
                    "title": ChatRoom.objects.get(id=thread_id).title or None
                },
            }) + "\n"

        return StreamingHttpResponse(
            stream_generator(),
            content_type="text/event-stream"
        )



# Fetch chat history
class ChatHistoryView(APIView):
    @extend_schema(
        responses={200: {"type": "array"}},
        description="Get full chat history for a thread",
        summary="Chat History"
    )
    def get(self, request, thread_id: str):
        user_id = request.user.id
        try:
            history = get_chat_history(thread_id, user_id)
            serializer = ChatMessageSerializer(history, many=True)
            return api_response(
                error=False,
                status_code=status.HTTP_200_OK,
                data=serializer.data,
                message="Chat history fetched successfully",
                metadata={'tolal_count': len(serializer.data)}
            )
        except ValueError as e:
            return api_response(
                error=True,
                status_code=status.HTTP_400_BAD_REQUEST,
                data=[],
                message=str(e)
            )
        except Exception as e:
            return api_response(
                error=True,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                data=[],
                message=f"An unexpected error occurred ({str(e)})"
            )

        