from django.contrib import admin
from .models import LangGraphCheckpoint, LangGraphWrite

# Register your models here.

@admin.register(LangGraphCheckpoint)
class LangGraphCheckpointAdmin(admin.ModelAdmin):
    list_display = ("thread_id", "checkpoint_id", "checkpoint_ns")
    readonly_fields = [f.name for f in LangGraphCheckpoint._meta.fields]


@admin.register(LangGraphWrite)
class LangGraphWriteAdmin(admin.ModelAdmin):
    list_display = (
        "thread_id",
        "checkpoint_ns",
        "checkpoint_id",
        "task_id",
        "idx",
        "channel",
        "type",
    )
