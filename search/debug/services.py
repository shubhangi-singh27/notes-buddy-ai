import copy

from search.services.search_engine import search_similar_chunks, rerank_chunks, embed_query, generate_answer
from search.services.context_compression import compress_context, llm_compress_context
from search.services.query_rewrite import rewrite_query


def run_debug_pipeline(*, user, question, config):
    if config["rewrite_query"]:
        retrieval_query, answer_query = rewrite_query(question)
    else:
        retrieval_query = question
        answer_query = question

    query_vector = embed_query(retrieval_query)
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

    retrieved_chunks = copy.deepcopy(
        retrieved["chunks"]
    )

    if config["rerank"]:
        reranked = rerank_chunks(
            retrieval_query, 
            retrieved_chunks
        )
    else:
        reranked = copy.deepcopy(retrieved_chunks)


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

    answer_result = generate_answer(
        question=answer_query,
        context=final_context,
        chunks=compressed,
    )

    return {
        "query": {
            "original": question,
            "retrieval_query": retrieval_query,
            "answer_query": answer_query,
            "rewrite_enabled": config["rewrite_query"],
        },
        "embedding": {
            "query_used": retrieval_query
        },
        "config": config,
        "retrieval": retrieved,
        "rerank": reranked,
        "compression": {
            "chunks": compressed,
            "tokens_before": tokens_before,
            "tokens_after": tokens_after,
        },
        "llm_compression": llm_compressed,
        "answer": answer_result,
    }

    