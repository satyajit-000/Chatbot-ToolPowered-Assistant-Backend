from langgraph.checkpoint.base import BaseCheckpointSaver, CheckpointTuple, Checkpoint, CheckpointMetadata, CheckpointTuple, ChannelVersions
from chat.models import ChatRoom
# from .models import LangGraphCheckpoint
from langchain_core.messages import BaseMessage
from langchain_core.runnables import RunnableConfig
import json, random
# from typing import Any
from chat.models import ChatRoom
from langchain_core.messages import BaseMessage

class DjangoCheckpointer(BaseCheckpointSaver):
    """
    Checkpointer for LangGraph using Django models.
    Stores the chatbot state in ChatRoom.state (JSONField).
    """

    @property
    def config_specs(self):
        return ['thread_id', 'user_id']

    def serialize_messages(self, messages):
        """Convert BaseMessage objects to JSON-serializable dicts."""
        serialized = []
        for msg in messages:
            if isinstance(msg, BaseMessage):
                serialized.append({
                    "type": msg.__class__.__name__,
                    "content": msg.content,
                    "additional_kwargs": getattr(msg, "additional_kwargs", {})
                })
            else:
                serialized.append(msg)
        return serialized

    # def get_tuple(self, config: RunnableConfig):
    #     thread_id = config["configurable"]["thread_id"]
    #     user_id = config["configurable"]["user_id"]

    #     try:
    #         room = ChatRoom.objects.get(id=thread_id, user_id=user_id)
    #         state = room.state or {}
    #         return CheckpointTuple(config=config,checkpoint=state, metadata={})
    #     except ChatRoom.DoesNotExist:
    #         return None

    # class Checkpoint(TypedDict):
    #     """State snapshot at a given point in time."""

    #     v: int
    #     """The version of the checkpoint format. Currently 1."""
    #     id: str
    #     """The ID of the checkpoint. This is both unique and monotonically
    #     increasing, so can be used for sorting checkpoints from first to last."""
    #     ts: str
    #     """The timestamp of the checkpoint in ISO 8601 format."""
    #     channel_values: dict[str, Any]
    #     """The values of the channels at the time of the checkpoint.
    #     Mapping from channel name to deserialized channel snapshot value.
    #     """
    #     channel_versions: ChannelVersions
    #     """The versions of the channels at the time of the checkpoint.
    #     The keys are channel names and the values are monotonically increasing
    #     version strings for each channel.
    #     """
    #     versions_seen: dict[str, ChannelVersions]
    #     """Map from node ID to map from channel name to version seen.
    #     This keeps track of the versions of the channels that each node has seen.
    #     Used to determine which nodes to execute next.
    #     """
    #     updated_channels: list[str] | None
    #     """The channels that were updated in this checkpoint.
    #     """


    def get_tuple(self, config: RunnableConfig):
        thread_id = config["configurable"]["thread_id"]
        user_id = config["configurable"]["user_id"]

        try:
            room = ChatRoom.objects.get(id=thread_id, user_id=user_id)
            # if not room.state:
            #     return None
            # state = room.state or {'v': 0, 'channel_values':{}, ''}

                
            # room.state must be the full dictionary saved in 'put'
            return CheckpointTuple(
                config=config,
                checkpoint=room.state or {'v': 0, 'channel_values':{}, 'channel_versions': {}, 'versions_seen': {}, 'id': thread_id, 'updated_channels': [], 'ts': '', 'step': 1}, 
                metadata={},
                parent_config=None # Optional: include if you support history/forking
            )
        except ChatRoom.DoesNotExist:
            return None

        
    # def get_next_version(self, current: str | None, channel: str) -> str:
    #     """
    #     Generate monotonically increasing version IDs.
    #     LangGraph uses channel names like 'v', 'messages', etc.
    #     """
    #     if current is None:
    #         current_v = 0
    #     elif isinstance(current, int):
    #         current_v = current
    #     else:
    #         current_v = int(current.split(".")[0])

    #     next_v = current_v + 1
    #     next_h = random.random()
    #     return f"{next_v:032}.{next_h:016}"


    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        thread_id = config["configurable"]["thread_id"]
        user_id = config["configurable"]["user_id"]

        room, _ = ChatRoom.objects.get_or_create(id=thread_id, user_id=user_id)

        # Serialize messages to JSON-friendly format
        if "messages" in checkpoint:
            checkpoint["messages"] = self.serialize_messages(checkpoint["messages"])
        existing_versions = room.versions or {}
        if "v" not in existing_versions:
            existing_versions["v"] = 0
        room.state = checkpoint  # Assuming state is a JSONField
        room.save()

        return config

    # def put(self, config: RunnableConfig, checkpoint: Checkpoint, metadata: CheckpointMetadata) -> RunnableConfig:
    #     thread_id = config["configurable"]["thread_id"]
    #     user_id = config["configurable"]["user_id"]

    #     # LangGraph provides 'checkpoint' as a full dict containing 'v', 'channel_values', etc.
    #     # You should save the WHOLE checkpoint object, not just the values.
    #     room, _ = ChatRoom.objects.get_or_create(id=thread_id, user_id=user_id)
        
    #     # Store the entire checkpoint object (which already includes the 'v' key)
    #     room.state = checkpoint 
    #     room.save()
    #     return config


    def delete_thread(self, thread_id: str) -> None:
        ChatRoom.objects.filter(id=thread_id).update(state={})
