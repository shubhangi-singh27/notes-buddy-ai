import re
import os
import math
import copy
from openai import OpenAI
from django.conf import settings
import logging
from typing import List, Dict, Any
from collections import defaultdict
import random
import tiktoken
import time

logger = logging.getLogger("search")


################### CONFIGURATION ###################
MODEL_CONTEXT_BUDGET = 10000
MAX_TOTAL_TOKENS_RATIO = 0.5
SPREAD_FACTOR = 1.2
MIN_CHUNK = 150
MAX_CHUNK = 900
MIN_TOTAL_TOKENS = 400
MIN_SENTENCE_SCORE = 0.15
MIN_WINDOWS_RATIO = 0.2
OVERLAP_TOLERANCE = 1
WINDOW_SIZE = 3

OPEN_AI_MODEL = "gpt-6-luna"
ENCODING_MODEL = "o200k_base"

openai_api_key = os.getenv("OPENAI_API_KEY") or getattr(settings, "OPENAI_API_KEY", None)

client = OpenAI(api_key=openai_api_key)

STOPWORDS = {
    "the", "is", "are", "a", "an", "of", "in", "on",
    "and", "or", "to", "for", "with", "by", "from",
    "that", "this", "it", "as", "at", "be", "was",
    "were", "which", "what", "when", "where", "how",
    "why", "who"
}

encoding = tiktoken.get_encoding(ENCODING_MODEL)


def clamp(value, min_value, max_value):
    return max(min_value, min(value, max_value))


################### TOKEN UTILITIES ###################

def count_tokens(text: str) -> int:
    if not text:
        return 0

    return len(encoding.encode(text))

################### TEXT UTILITIES ###################

def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

def split_sentences(text: str) -> List[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if s.strip()]

def tokenize_words(text: str) -> List[str]:
    words = re.findall(r"\b\w+\b", text.lower())
    return [w for w in words if w not in STOPWORDS]


################### SCORING ###################

def score_sentence(
    sentence: str,
    sentence_index: int,
    question_tokens: set,
) -> float:
    
    sentence_tokens = set(tokenize_words(sentence))
    if not sentence_tokens:
        return 0.0

    overlap = question_tokens.intersection(sentence_tokens)
    keyword_density = len(overlap) / (len(sentence_tokens) ** 0.5)
    # High density → focused sentence, Low density → noisy sentence
    keyword_coverage = len(overlap) / max(len(question_tokens), 1)  
    # High coverage → sentence answers more of the question, Low coverage → partial match

    keyword_score = 0.7 * keyword_density + 0.3 * keyword_coverage

    positional_score = 1.0 / (0.1 * sentence_index + 1)

    final_score = (
        0.75 * keyword_score
        + 0.25 * positional_score
    )

    return final_score


################### COMPRESSION FUNCTION ###################

def compress_context(
    chunks: List[Dict[str, Any]],
    question: str,
    question_vector: List[float] = None
) -> tuple[list[dict[str, Any]], int, int]:

    if not chunks:
        return [], 0, 0

    start = time.perf_counter()

    question_tokens = set(tokenize_words(question))

    chunks_text = "\n\n".join(c["text"] for c in chunks)
    chunks_token_count = count_tokens(chunks_text)
    ratio_budget = math.ceil(MAX_TOTAL_TOKENS_RATIO * chunks_token_count)
    budget = min(ratio_budget, MODEL_CONTEXT_BUDGET)
    max_total_tokens = max(MIN_TOTAL_TOKENS, budget)

    num_chunks = len(chunks)
    base = max_total_tokens//(max(num_chunks, 1))
    max_per_chunk_tokens = clamp(base*SPREAD_FACTOR, MIN_CHUNK, MAX_CHUNK)

    total_tokens_before = sum(count_tokens(c["text"]) for c in chunks)

    compressed_chunks = []
    total_tokens_after = 0

    for chunk in chunks:
        original_text = normalize_text(chunk.get("text", ""))
        # chunk_similarity = float(chunk.get("combined_score", 0.0))

        if not original_text:
            continue

        original_token_count = count_tokens(original_text)

        # if the chunk is small enough, just add it to the compressed chunks
        if original_token_count <= max_per_chunk_tokens:
            compressed_chunk = copy.deepcopy(chunk)
            compressed_chunk["compressed_text"] = original_text
            compressed_chunk.setdefault("meta", {})
            compressed_chunk["meta"]["compression"] = {
                "method": "original",
                "tokens_before": original_token_count,
                "tokens_after": original_token_count
            }
            compressed_chunks.append(compressed_chunk)
            total_tokens_after += original_token_count

            continue

        # split the chunk into sentences and count tokens for each sentence
        sentences = split_sentences(original_text)
        sentence_tokens = [count_tokens(s) for s in sentences]

        if not sentences:
            continue

        # score sentences based on keyword overlap and positional relevance
        scored_sentences = []

        for idx, sentence in enumerate(sentences):
            score = score_sentence(sentence, idx, question_tokens)
            scored_sentences.append(score)

        # apply minimum score threshold to avoid low-quality sentences
        scored_sentences = [
            max(score, MIN_SENTENCE_SCORE) 
            for score in scored_sentences
        ]

        # create windows of sentences and score them
        windows = []
        for i in range(len(sentences)):
            window_sentences = sentences[i: i+WINDOW_SIZE]
            if not window_sentences:
                continue

            window_tokens = sum(sentence_tokens[i: i+WINDOW_SIZE])

            if window_tokens > max_per_chunk_tokens:
                continue
            
            window_text = " ".join(window_sentences)

            window_scores = scored_sentences[i: i+WINDOW_SIZE]
            window_score = (
                (sum(window_scores) / len(window_scores))
                * (1 + 0.3 * chunk["scores"].get("combined_score", 0.0))
            )
            windows.append((i, window_text, window_score, window_tokens))

        # sort windows by score in descending order
        windows.sort(key=lambda x: x[2], reverse=True)

        selected_token_count = 0
        selected_windows = []

        selected_indices = set()
        for start_idx, text, score, tokens in windows:
            window_range = set(range(start_idx, start_idx + WINDOW_SIZE))

            if len(selected_indices.intersection(window_range)) > OVERLAP_TOLERANCE:
                continue

            if selected_token_count + tokens > max_per_chunk_tokens:
                continue
            
            selected_windows.append((start_idx, text))
            selected_token_count += tokens
            selected_indices.update(window_range)

        # sort selected windows by start index in ascending order
        selected_windows.sort(key=lambda x: x[0])

        # if the number of selected windows is less than the minimum number of windows, add more windows
        if len(selected_windows) < max(1, math.ceil(MIN_WINDOWS_RATIO * len(windows))):
            for start_idx, text, score, tokens in windows:
                if (start_idx, text) in selected_windows:
                    continue

                if selected_token_count + tokens > max_per_chunk_tokens:
                    continue

                selected_windows.append((start_idx, text))
                selected_token_count += tokens

                if len(selected_windows) >= max(1, math.ceil(MIN_WINDOWS_RATIO * len(windows))):
                    break

        if not selected_windows:
            top_indices = sorted(
                range(len(scored_sentences)),
                key = lambda i: scored_sentences[i],
                reverse = True
            )
            compressed_text = " ".join(sentences[i] for i in sorted(top_indices[:WINDOW_SIZE]))
        else:
            compressed_text = " ".join(w[1] for w in selected_windows)

        selected_token_count = count_tokens(compressed_text)

        # build a copy of chunks with compressed text and meta data
        compressed_chunk = copy.deepcopy(chunk)
        compressed_chunk["compressed_text"] = compressed_text
        compressed_chunk.setdefault("meta", {})
        compressed_chunk["meta"]["compression"] = {
            "method": "window",
            "window_size": WINDOW_SIZE,
            "tokens_before": original_token_count,
            "tokens_after": selected_token_count
        }

        # add the compressed chunk to the list of compressed chunks
        compressed_chunks.append(compressed_chunk)
        total_tokens_after += compressed_chunk["meta"]["compression"].get(
            "tokens_after",
            count_tokens(chunk["text"])
        )

    # if the total number of tokens in the compressed chunks is greater than the maximum total tokens, trim the chunks
    if total_tokens_after > ratio_budget:
        compressed_chunks.sort(key=lambda c: c["scores"].get("combined_score", 0.0), reverse=True)

        doc_groups = defaultdict(list)

        # dictionary with key as document_id and value as list of chunks
        for chunk in compressed_chunks:
            doc_groups[chunk["document_id"]].append(chunk)
        
        # sort chunks in each document by similarity in descending order
        for doc_id in doc_groups:
            doc_groups[doc_id].sort(key=lambda x: x["scores"]["combined_score"], reverse=True)

        trimmed_chunks = []
        running_total = 0

        doc_ids = list(doc_groups.keys())
        # sort documents by similarity in descending order
        doc_ids = sorted(
            doc_groups.keys(),
            key = lambda d: doc_score(doc_groups[d]),
            reverse = True
        )
        pointers = {doc_id: 0 for doc_id in doc_ids} # pointers to each document in the trimmed chunks

        while True:
            added = False

            for doc_id in doc_ids:
                idx = pointers[doc_id]
                
                # check if we have picked all chunks sent for compression from this document
                if idx >= len(doc_groups[doc_id]):
                    continue 

                chunk = doc_groups[doc_id][idx]
                chunk_tokens = chunk["meta"]["compression"].get(
                    "tokens_after",
                    count_tokens(chunk["text"])
                )

                if running_total + chunk_tokens <= ratio_budget:
                    trimmed_chunks.append(chunk)
                    running_total += chunk_tokens
                    pointers[doc_id] += 1   # if chunk is added then increment the pointer to doc_id
                    added = True
    
            if not added:
                break

        compressed_chunks = trimmed_chunks
        total_tokens_after = running_total

    if total_tokens_before > 0:
        reduction = ((total_tokens_before - total_tokens_after)/total_tokens_before)*100
    else:
        reduction = 0.0

    logger.info(
        "[compression] tokens_before=%s tokens_after=%s reduction=%.2f%%",
        total_tokens_before,
        total_tokens_after,
        reduction,
    )
    
    end = time.perf_counter()
    logger.info(f"[compression] time taken: {end - start} seconds")

    return compressed_chunks, total_tokens_before, total_tokens_after


def doc_score(chunks):
    sims = sorted([c["scores"].get("combined_score", 0.0) for c in chunks], reverse=True)
    topk = sims[:3]
    return sum(topk) / max(len(topk), 1)


def serialize_chunk_refs(chunks):
    return [
        {
            "chunk_id": c["chunk_id"],
            "document_id": c["document_id"],
            "document_name": c["document_name"],
            "chunk_index": c.get("chunk_index")
        }
        for c in chunks
    ]


################### LLM COMPRESSION FUNCTION ###################

def llm_compress_context(chunks, question):

    start = time.perf_counter()
    total_tokens = sum(
        count_tokens(c.get("compressed_text", c["text"]))
        for c in chunks
    )

    skip_llm_compression = total_tokens < 500

    combined_text = "\n\n".join(c.get("compressed_text", c["text"]) for c in chunks)

    if skip_llm_compression:
        logger.info("Skipping LLM compression because total tokens is less than 500")
        end = time.perf_counter()
        logger.info(f"[llm_compression] time taken: {end - start} seconds")
        return {
            "input_tokens": total_tokens,
            "input_chunks": serialize_chunk_refs(chunks),
            "input_text": combined_text,
            "output_text": combined_text,
            "meta": {
                "model": OPEN_AI_MODEL,
                "skipped": True,
                "reason": "below_token_threshold",
                "latency_ms": int((end - start) * 1000)
            }
        }

    compression_prompt = """
You are given context extracted from documents.

Your job:
Extract ONLY the information needed to answer the question.

Rules:
- Keep facts, definitions, numbers, relationships
- Remove repetition, examples, filler
- Do NOT add new information
- Do NOT summarize broadly
- Preserve technical accuracy
- Retain partially relevant information if it could contribute to answering the question
- Do not discard information solely due to weak direct relevance
- Prefer slightly more information over missing important context
"""

    user_prompt = f"""
Question:
{question}

Context:
{combined_text}

Output:
A concise, factual context that directly helps answer the question.
"""

    response = client.chat.completions.create(
        model=OPEN_AI_MODEL,
        messages=[
            {"role": "system", "content": compression_prompt},
            {"role": "user", "content": user_prompt}
        ]
    )

    content = response.choices[0].message.content

    if not content or not content.strip():
        raise ValueError("LLM compression returned empty content")

    compressed_output = content.strip()

    end = time.perf_counter()
    logger.info(f"[llm_compression] time taken: {end - start} seconds")

    return {
        "input_tokens": total_tokens,
        "input_chunks": serialize_chunk_refs(chunks),
        "input_text": combined_text,
        "output_text": compressed_output,
        "meta": {
            "model": OPEN_AI_MODEL,
            "skipped": False,
            "reason": None,
            "latency_ms": int((end - start) * 1000)
        }
    }