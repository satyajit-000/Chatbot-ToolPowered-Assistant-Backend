class ChatService:

    @staticmethod
    def run_chat(message: str, thread_id: str, user_id: int) -> str:
        """
        Return a dummy response for now.
        Later, integrate LLM or chatbot logic here.
        """
        return f"Echo: {message}"  # simple placeholder

    @staticmethod
    def stream_chat(message: str, thread_id: str, user_id: int):
        """
        Generator for streaming responses.
        Currently yields a single dummy message.
        """
        yield {"role": "assistant", "content": f"Echo (stream): {message}"}
