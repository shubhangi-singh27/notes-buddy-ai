from django.contrib import admin
from .models import QueryRun

@admin.register(QueryRun)
class QueryRunAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "question",
        "execution_type",
        "query_scope",
        "status",
        "started_at",
        "failure_stage",
        "duration_ms"
    )

    list_filter = (
        "status",
        "started_at",
    )

    search_fields = (
        "question",
        "error_message",
        "user__username",
    )

    readonly_fields = (
        "started_at",
        "completed_at"
    )
