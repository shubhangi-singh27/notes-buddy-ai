# Debug Endpoint Contract

Endpoint:

POST /api/search/debug/query/

Purpose:

Execute the complete RAG pipeline and return an observable execution trace.

---

# Request

```json
{
  "question": "What is TCP?",

  "rewrite_query": true,

  "rerank": true,

  "compression": true,

  "llm_compression": true,

  "top_k": 8,

  "vector_limit": 20,
  "fts_limit": 20,

  "vector_weight": 0.7,
  "fts_weight": 0.3
}
```

---

# Response

```json
{
  "query": {},
  "embedding": {},
  "config": {},
  "retrieval": {},
  "rerank": [],
  "compression": {},
  "llm_compression": {},
  "answer": {}
}
```

---

# query

Information about query transformations.

Type:

```typescript
{
    original: string;
    retrieval_query: string;
    answer_query: string;
    rewrite_enabled: boolean;
}
```

Example:

```json
{
  "original": "What is TCP?",
  "retrieval_query": "TCP protocol working and reliability mechanism",
  "answer_query": "What is TCP and how does it work?",
  "rewrite_enabled": true
}
```

---

# embedding

Information about embedding stage.

Type:

```typescript
{
    query_used: string;
}
```

Example:

```json
{
    "query_used": "TCP protocol working and reliability mechanism"
}
```

---

# config

Execution configuration used for this run.

Type:

```typescript
{
    rewrite_query: boolean;
    rerank: boolean;
    compression: boolean;
    llm_compression: boolean;

    top_k: number;
    vector_limit: number;
    fts_limit: number;

    vector_weight: number;
    fts_weight: number;
}
```

---

# retrieval

Output of hybrid retrieval.

Type:

```typescript
{
    meta: {
        weights: {
            vector_weight: number;
            fts_weight: number;
        };
    };

    chunks: Chunk[];
}
```

---

# rerank

Output after reranking.

Type:

```typescript
Chunk[]
```

---

# compression

Output after window-based compression.

Type:

```typescript
{
    chunks: Chunk[];

    tokens_before: number | null;
    tokens_after: number | null;
}
```

---

# llm_compression

Output after LLM compression.

Type:

```typescript
{
    input_tokens: number;

    input_chunks: ChunkReference[];

    input_text: string;

    output_text: string;

    meta: {
        model: string;
        skipped: boolean;
        reason: string | null;
        latency_ms: number;
    };
}
```

Disabled state:

```json
{
    "executed": false,
    "reason": "disabled"
}
```

---

# answer

Final answer generation output.

Type:

```typescript
{
    answer: string;

    sources: Source[];

    prompt: {
        system: string;
        user: string;
    };

    meta: {
        model: string;
        latency_ms: number;
    };
}
```

---

# Chunk

Type:

```typescript
{
    chunk_id: number;

    document_id: number;

    document_name: string;

    chunk_index: number;

    text: string;

    compressed_text?: string;

    scores: {
        rrf_score: number;
        vector_score: number;
        fts_score: number;
        combined_score: number;

        rerank_score?: number;
    };

    meta?: {
        retrieval_index?: number;
        rerank_index?: number;
    };
}
```

---

# ChunkReference

Type:

```typescript
{
    chunk_id: number;

    document_id: number;

    document_name: string;

    chunk_index: number;
}
```

---

# Source

Type:

```typescript
{
    document_name: string;

    chunk_index: number;

    text: string;
}
```