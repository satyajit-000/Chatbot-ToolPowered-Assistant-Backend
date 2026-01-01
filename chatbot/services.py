from chat.models import ChatRoom, ChatMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from .tools import * # import all tools
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from chatbot.checkpointer import DjangoCheckpointer
from typing import TypedDict, Annotated, Generator
from langgraph.graph.message import add_messages
import os, json
from django.db import connection
from django.db.models import Q



def get_sqlite_conn():
    """
    Returns the raw sqlite3 connection used by Django.
    """
    conn = connection.connection
    if conn is None:
        # Ensure Django initializes the connection
        connection.ensure_connection()
        conn = connection.connection
    return conn

checkpointer = SqliteSaver(conn=get_sqlite_conn())

# make tool lists
tools = [
    search_tool, 
    google_search,
    scrape_webpage,
    calculator, 
    get_stock_price, 
    current_datetime,
    get_geocoding, 
    get_weather, 
    search_youtube,
    advanced_calculator, 
    mathematical_conversions, 
    calculate_bmi, 
]

# LLMs
llm = ChatOpenAI()
llm_title = ChatOpenAI()
llm_with_tools = llm.bind_tools(tools)

# Define state
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# Define nodes
def chat_node(state: ChatState) -> ChatState:
    # take user querry from state
    messages = state['messages']
    if not messages or not isinstance(messages[0], SystemMessage):
        assistant_name = os.getenv("ASSISTANT_NAME", "")
        messages = [
            SystemMessage(
                content=(
                    f"You are {assistant_name}, an intelligent, polite, and professional AI assistant. "
                    "You help users by providing clear, accurate, and concise answers. "
                    "If a question is ambiguous, ask for clarification. "
                    "When explaining technical topics, be structured and practical. "
                    "Do not hallucinate; if you are unsure, say so. "
                    "Maintain a friendly and respectful tone at all times."
                )
            ),
            *messages
        ]

    # send to llm_with_tools
    response = llm_with_tools.invoke(messages)

    # response store state
    return {'messages': [response]}

def generate_title_node(state: ChatState, config) -> ChatState:
    thread_id = config["configurable"]["thread_id"]
    user_id = config["configurable"]["user_id"]

    messages = list(state["messages"])
    initial_chats = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            initial_chats.append(msg)
        elif isinstance(msg, AIMessage):
            # Only include AI messages WITHOUT tool calls
            if not hasattr(msg, 'tool_calls') or not msg.tool_calls:
                initial_chats.append(msg)

    initial_chats = initial_chats[:4]

    if not initial_chats:
        return state

    rules = [
        "Output exactly one single line without any additional lines",
        "Ensure the title length is strictly between 3 and 5 words (3 & 5 included)",
        "Use the minimum number of words while still conveying a clear meaningful idea",
        "Use only simple plain English words that are easy to understand",
        "Do not use quotes emojis or any punctuation except a hyphen if needed",
        "Do not include explanations notes comments or any extra text",
        "The title must directly reflect and be based on the user question",
        "If the intent is unclear return nothing (empty string)"
    ]

    prompt = [
        SystemMessage(
            f"You are generating a chatroom title.\n"
            f"Rules:\n{chr(10).join(f'{i+1}. {r}' for i, r in enumerate(rules))}\n\n"
            "Return only the title text."
        ),
        *initial_chats
    ]

    title = llm_title.invoke(prompt).content.strip()
    if not title:
        return state
    
    print(title, initial_chats)

    cleaned = ''.join(c for c in title if c.isalnum() or c in {' ', '-', '?'})
    if cleaned.strip():
        room = ChatRoom.objects.filter(
            id=thread_id,
            user_id=user_id
        ).filter(
            Q(title__isnull=True) | Q(title='') | Q(title__regex=r'^\s*$')
        )
        # has_title = queryset.filter(title__regex=r'\S')
        room.update(title=cleaned.strip())

        print(cleaned, room)

    return state


def check_title_condition(state: ChatState, config) -> str:
    thread_id = config["configurable"]["thread_id"]
    user_id = config["configurable"]["user_id"]

    queryset = ChatRoom.objects.filter(
        id=thread_id,
        user_id=user_id,
        title__isnull=False
    ).exclude(title='')
        
    has_title = queryset.filter(title__regex=r'\S').exists()
    return "skip_title" if has_title else "generate_title"


def get_graph():
    tool_node = ToolNode(tools)
    graph = StateGraph(ChatState)

    graph.add_node("generate_title", generate_title_node)
    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", tool_node)

    graph.add_edge(START, "chat_node")

    graph.add_conditional_edges(
        START,
        check_title_condition,
        {
            "generate_title": "generate_title",
            "skip_title": END,
        }
    )

    graph.add_conditional_edges(
        "chat_node",
        tools_condition
    )

    graph.add_edge("tools", "chat_node")
    graph.add_edge("chat_node", END)
    graph.add_edge("generate_title", END)

    chatbot = graph.compile(checkpointer=checkpointer)
    return graph, chatbot

_, chatbot = get_graph()

def get_config(thread_id: str, user_id: int):
    config =  {
        'configurable': {
            'thread_id': thread_id,
            'user_id': user_id
        },
        'metadata': {
            'thread_id': thread_id,
            'user_id': user_id
        },
        'run_name': 'chat_turn'
    }

    return config


def get_chat_response(user_message: str, thread_id: str, user_id: int) -> str:
    config = get_config(thread_id, user_id)
    
    response = chatbot.invoke(
        {'messages': [HumanMessage(content=user_message)]},
        config=config
    )

    
    # Get last assistant message
    assistant_content = response['messages'][-1]
    return assistant_content


def get_chat_stream(user_message: str, thread_id: str, user_id: int) -> Generator:

    config = get_config(thread_id, user_id)

    stream = chatbot.stream(
        { 'messages': [HumanMessage(content=user_message)] },
        config=config,
        stream_mode='messages'
    )

    return stream

def get_chat_history(thread_id: str, user_id: int):
    if not thread_id or not user_id:
        raise ValueError('Thread Id and User Id are required')
    
    # Check if thread exists
    if not ChatRoom.objects.filter(id=thread_id, user_id=user_id).exists():
        return []  # return empty list if thread not found

    config = get_config(thread_id, user_id)
    state = chatbot.get_state(config=config)
    
    messages = state.values.get('messages', [])

    history = [
        {
            'role': 'user' if isinstance(msg, HumanMessage) else 'assistant',
            'content': msg.content,
            'id': msg.id,
            # 'tool_calls': json.dumps(msg.tool_calls) or None if isinstance(msg, AIMessage) else None,
        }
        for msg in messages
        if msg.content and isinstance(msg, (HumanMessage, AIMessage))
    ]

    return history
