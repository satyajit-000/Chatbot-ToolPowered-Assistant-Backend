from django.db import models
from chat.models import ChatRoom
from user.models import User
import uuid
# Create your models here.

class LangGraphCheckpoint(models.Model):
    thread_id = models.TextField()
    checkpoint_ns = models.TextField(default="")
    checkpoint_id = models.TextField()

    parent_checkpoint_id = models.TextField(null=True, blank=True)
    type = models.TextField(null=True, blank=True)

    checkpoint = models.BinaryField()
    metadata = models.BinaryField(null=True, blank=True)

    class Meta:
        db_table = "checkpoints"
        managed = False
        unique_together = (
            "thread_id",
            "checkpoint_ns",
            "checkpoint_id",
        )

class LangGraphWrite(models.Model):
    thread_id = models.TextField()
    checkpoint_ns = models.TextField(default="")
    checkpoint_id = models.TextField()

    task_id = models.TextField()
    idx = models.IntegerField()

    channel = models.TextField()
    type = models.TextField(null=True, blank=True)

    value = models.BinaryField()

    class Meta:
        db_table = "writes"
        managed = False
        unique_together = (
            "thread_id",
            "checkpoint_ns",
            "checkpoint_id",
            "task_id",
            "idx",
        )
