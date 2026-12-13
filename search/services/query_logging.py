from django.utils import timezone
from search.models import QueryRun

def create_query_run(
    *, 
    user, 
    question, 
    config,
    execution_type,
    query_scope,
    document=None
):

    return QueryRun.objects.create(
        user=user,
        question=question,
        config=config,
        execution_type=execution_type,
        query_scope=query_scope,
        document=document,
        status="running",
    )


def complete_query_run(
    *,
    query_run_id,
    pipeline_trace,
    answer,
    duration_ms
):

    updated = QueryRun.objects.filter(
        id=query_run_id,
        status="running"
    ).update(
        pipeline_trace=pipeline_trace,
        answer=answer,
        status="completed",
        completed_at=timezone.now(),
        duration_ms=duration_ms,
    )

    return updated == 1


def fail_query_run(
    *,
    query_run_id,
    pipeline_trace,
    error_type,
    error_message,
    failure_stage,
    duration_ms
):

    updated = QueryRun.objects.filter(
        id=query_run_id,
        status="running"
    ).update(
        pipeline_trace=pipeline_trace,
        status="failed",
        error_type=error_type,
        error_message=error_message,
        failure_stage=failure_stage,
        completed_at=timezone.now(),
        duration_ms=duration_ms,
    )

    return updated == 1