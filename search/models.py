from django.db import models
from django.conf import settings
from documents.models import Document

class QueryRun(models.Model):
    STATUS_CHOICES = [
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    EXECUTION_TYPE_CHOICES = [
        ("debug", "Debug"),
        ("production", "Production"),
    ]

    QUERY_SCOPE_CHOICES = [
        ("global", "Global"),
        ("document", "Document"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="query_runs"
    )

    question = models.TextField()

    config = models.JSONField(default=dict)

    execution_type = models.CharField(
        max_length=20,
        choices=EXECUTION_TYPE_CHOICES,
        default="debug"
    )

    query_scope = models.CharField(
        max_length=20,
        choices=QUERY_SCOPE_CHOICES,
        default="global"
    )

    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="query_runs"
    )

    pipeline_trace = models.JSONField(default=dict)

    answer = models.JSONField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="running"
    )

    error_type = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    error_message = models.TextField(blank=True, null=True)

    failure_stage = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    started_at = models.DateTimeField(auto_now_add=True)

    completed_at = models.DateTimeField(blank=True, null=True)

    duration_ms = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["user", "-started_at"]),
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self):
        return f"QueryRun {self.id} - {self.status}"