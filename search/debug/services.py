import copy
import time
import logging 
from django.utils import timezone
from search.models import QueryRun

from search.services.search_engine import search_similar_chunks, rerank_chunks, embed_query, generate_answer
from search.services.context_compression import compress_context, llm_compress_context
from search.services.query_rewrite import rewrite_query
from search.services.query_logging import create_query_run, complete_query_run, fail_query_run


logger = logging.getLogger("search.debug")


def run_debug_pipeline(*, user, question, config):
    start_time = time.perf_counter()

    current_stage = "initialization"
    pipeline_trace = {}

    query_run = None
    try:
        query_run = create_query_run(
            user=user,
            question=question,
            config=config,
            execution_type="debug",
            query_scope="global",
        )
    except Exception as e:
        logger.exception(
            "Failed to create a QueryRun record. "
            "Continue without evaluation logging."
        )

    failure_type = None
    failure_message = None

    try:
        current_stage = "query_rewriting"
        if config["rewrite_query"]:
            retrieval_query, answer_query = rewrite_query(question)
        else:
            retrieval_query = question
            answer_query = question

        pipeline_trace["query_rewriting"] = {
            "original": question,
            "retrieval_query": retrieval_query,
            "answer_query": answer_query,
            "rewrite_enabled": config["rewrite_query"],
        }

        current_stage = "embedding"

        query_vector = embed_query(retrieval_query)

        pipeline_trace["embedding"] = {
            "query_used": retrieval_query
        }

        current_stage = "retrieval"

        retrieved = search_similar_chunks(
            user=user,
            query_vector=query_vector,
            question=retrieval_query,
            top_k=config["top_k"],
            vector_limit=config["vector_limit"],
            fts_limit=config["fts_limit"],
            vector_weight=config["vector_weight"],
            fts_weight=config["fts_weight"],
        )

        pipeline_trace["retrieval"] = retrieved

        retrieved_chunks = copy.deepcopy(
            retrieved["chunks"]
        )

        current_stage = "reranking"

        if config["rerank"]:
            reranked = rerank_chunks(
                retrieval_query, 
                retrieved_chunks
            )
        else:
            reranked = copy.deepcopy(retrieved_chunks)

        pipeline_trace["reranking"] = reranked

        current_stage = "compression"

        if config["compression"]:
            compressed, tokens_before, tokens_after = compress_context(
                reranked,
                retrieval_query,
                query_vector,
            )
        else:
            compressed = copy.deepcopy(reranked)
            tokens_before = None
            tokens_after = None

        compression_result = {
            "chunks": compressed,
            "tokens_before": tokens_before,
            "tokens_after": tokens_after,
        }

        pipeline_trace["compression"] = compression_result

        current_stage = "llm_compression"

        if config["llm_compression"]:
            llm_compressed = llm_compress_context(
                compressed,
                answer_query,
            )
            final_context = llm_compressed["output_text"]
        else:
            llm_compressed = {
                "executed": False,
                "reason": "disabled",
            }
            final_context = "\n\n".join(
                c.get("compressed_text", c["text"])
                for c in compressed
            )

        pipeline_trace["llm_compression"] = llm_compressed

        current_stage = "answer_generation"

        answer_result = generate_answer(
            question=answer_query,
            context=final_context,
            chunks=compressed,
        )

        if not answer_result["success"]:
            error = answer_result["error"]

            failure_type = error["type"]
            failure_message = error["message"]  

            raise RuntimeError(
                f"Answer generation failed: {error['message']}"
            )

        result = {
            "query": pipeline_trace["query_rewriting"],
            "embedding": pipeline_trace["embedding"],
            "config": config,
            "retrieval": retrieved,
            "rerank": reranked,
            "compression": compression_result,
            "llm_compression": llm_compressed,
            "answer": answer_result,
        }

        if query_run:
            try:
                complete_query_run(
                    query_run_id=query_run.id,
                    pipeline_trace=pipeline_trace,
                    answer=answer_result,
                    duration_ms=int(
                        (time.perf_counter() - start_time) * 1000
                    ),
                )

            except Exception as e:
                logger.exception(
                    "Failed to save completed QueryRun record. "
                    "Returning generated answer anyway. "
                    f"query_run_id: {query_run.id}"
                )

        return result

    except Exception as e:
        if query_run:
            try:
                query_run.pipeline_trace = pipeline_trace
                query_run.status = "failed"
                query_run.error_type = failure_type or type(e).__name__
                query_run.error_message = failure_message or str(e)
                query_run.failure_stage = current_stage
                query_run.completed_at = timezone.now()
                query_run.duration_ms = int(
                    (time.perf_counter() - start_time) * 1000
                )

                fail_query_run(
                    query_run_id=query_run.id,
                    pipeline_trace=pipeline_trace,
                    error_type=failure_type or type(e).__name__,
                    error_message=failure_message or str(e),
                    failure_stage=current_stage,
                    duration_ms=int(
                        (time.perf_counter() - start_time) * 1000
                    ),
                )

            except Exception:
                logger.exception(
                    "Failed to save failed QueryRun. "
                    f"query_run_id={query_run.id}"
                )

        # Preserve the original pipeline exception
        raise   