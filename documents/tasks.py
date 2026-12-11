from documents.models import Document, DocumentChunk
from documents.utils.extract_text import extract_text, save_extracted_text
from documents.utils.chunking import chunk_text
from documents.utils.embeddings import embed_texts
from documents.tasks_summary import generate_summary_task
from celery import shared_task
from celery.exceptions import MaxRetriesExceededError
import logging
import functools
import os
import redis
from django.conf import settings
from redis.exceptions import LockError
from django.contrib.postgres.search import SearchVector
from billiard.exceptions import SoftTimeLimitExceeded
from django.db.models import F
from django.db import transaction


logger = logging.getLogger("documents")

BATCH_SIZE = 100

CHUNK_BATCH_LOCK_TIMEOUT = int(os.getenv("CHUNK_BATCH_LOCK_TIMEOUT", "360"))
CHUNK_BATCH_LOCK_BLOCKING = int(os.getenv("CHUNK_BATCH_LOCK_BLOCKING_SEC", "200"))

@functools.lru_cache(maxsize=1)
def _redis_client():
    url = getattr(settings, "CELERY_BROKER_URL", None)
    if not url:
        raise RuntimeError(
            "CELERY_BROKER_URL is not set, Redis is required for per-document chunk batch locking."
        )
    return redis.Redis.from_url(url)


def _document_chunk_batch_lock(document_id):
    key = f"notes_buddy:chunk_batch:{document_id}"
    return _redis_client().lock(
        key,
        timeout=CHUNK_BATCH_LOCK_TIMEOUT,
        sleep=0.05,
        blocking_timeout=CHUNK_BATCH_LOCK_BLOCKING
    )


def rollback_incomplete_chunk_processing(document_id):
    with transaction.atomic():
        doc = Document.objects.select_for_update().get(pk=document_id)

        # Check doc status
        if doc.status not in ("processing_chunks", "processing_delayed"):
            return

        failed_version = doc.current_chunk_version
        
        # Previous successful version
        prev_version = failed_version - 1

        # Delete chunks with failed version  
        DocumentChunk.objects.filter(
            document_id=document_id,
            chunk_version=failed_version
        ).delete()


        # Count the chunks of previous successful version
        prev_count = DocumentChunk.objects.filter(
            document_id=document_id,
            chunk_version=prev_version
        ).count()

        # Change chunks version, doc status, total and processed chunk count
        if prev_count > 0:
            Document.objects.filter(id=document_id).update(
                current_chunk_version=prev_version,
                total_chunks=prev_count,
                processed_chunks=prev_count,
                status="ready"
            )
        # If no previous version chunks existed (like for version 1)
        else:
            Document.objects.filter(id=document_id).update(
                current_chunk_version=max(prev_version, 1),
                total_chunks=0,
                processed_chunks=0,
                status="extracted"
            )


def sync_processed_chunks_and_status(document_id, chunk_version, request_id=None):
    # Get total chunks in this doc
    total_chunks = (
        Document.objects.filter(id=document_id)
        .values_list("total_chunks", flat=True)
        .first()
    )

    if not total_chunks:
        return

    # Total embedded chunks
    embedded_total = DocumentChunk.objects.filter(
        document_id=document_id,
        chunk_version=chunk_version,
        embedding__isnull=False
    ).count()

    # Update processed_chunks in Document DB
    Document.objects.filter(
        id=document_id,
        current_chunk_version=chunk_version
    ).update(processed_chunks=embedded_total)

    doc = Document.objects.only(
        "processed_chunks", "total_chunks", "current_chunk_version", "status"
    ).get(id=document_id)

    if doc.processed_chunks < doc.total_chunks:
        return

    # Update status to ready if processed_chunks is gte total_chunks
    updated = Document.objects.filter(
        id=document_id,
        status="processing_chunks",
        current_chunk_version=chunk_version
    ).update(status="ready")

    if updated:
        logger.info(f"Document {document_id} marked as ready")
        DocumentChunk.objects.filter(document_id=document_id).exclude(
            chunk_version=chunk_version
        ).delete()

        generate_summary_task.delay(document_id, request_id)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=30, retry_kwargs={"max_retries": 3}, soft_time_limit=180,)
def process_document(self, document_id, request_id=None):
    if request_id:
        from notes_buddy.core.middleware import _request_id
        _request_id.value = request_id

    logger.info(f"Started for document {document_id}")
    try:
        doc = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        logger.error(f"Document with id {document_id} does not exist")
        return

    try:
        file_path = doc.file.path
        logger.info(f"[process_document] Extracting text from: {file_path}")
        # Extract text from the document
        text = extract_text(file_path)
        # logger.info(f"Text extracted: {text[:2000]}")
        logger.info(f"Text extracted ({len(text)} chars)")

        save_extracted_text(doc, text)
        logger.info(f"Saved extracted text to file")

        doc.extracted_text = text
        doc.status = "extracted"
        doc.save(update_fields=["extracted_text", "status"])

        # Delete existing chunks for this document
        # DocumentChunk.objects.filter(document=doc).delete()

        process_extracted_document(
            doc=doc,
            text=text,
            request_id=request_id,
        )

    except SoftTimeLimitExceeded:
        logger.warning(f"Soft time limit exceeded for document {document_id}")
        try:
            rollback_incomplete_chunk_processing(document_id)
        except Document.DoesNotExist:
            pass

        doc.refresh_from_db()
        if doc.status not in ("ready", "extracted"):
            doc.status = "processing_delayed"
            doc.save(update_fields=["status"])
            logger.error(f"Document {document_id} marked as delayed")
        else:
            logger.info(f"Document {document_id} rolled back to previous version")
        
        raise
    
    except Exception as e:
        logger.exception(f"Error processing document {doc.original_file_name}: {e}")
        try:
            rollback_incomplete_chunk_processing(document_id)
        except Document.DoesNotExist:
            pass

        doc.refresh_from_db()
        if doc.status not in ("ready", "extracted"):
            doc.status = "error"
            doc.save(update_fields=["status"])
            logger.error(f"Document {document_id} marked as error")
        else:
            logger.info(f"Document {document_id} rolled back to previous version")

        return {"status": "failed", "document_id": doc.id}


def process_extracted_document(doc, text, request_id=None):
    try:
        document_id = doc.id
        # Get current chunk version and increment it and set status to processing_chunks
        updated = Document.objects.filter(id=document_id).update(
            current_chunk_version=F("current_chunk_version") + 1,
            status="processing_chunks"
        )

        doc.refresh_from_db()
        new_version = doc.current_chunk_version

        # Chunk the text
        chunks = chunk_text(text)
        logger.info(f"Created {len(chunks)} chunks")

        # Set total chunks and processed chunks to 0
        total_chunks = len(chunks)

        if total_chunks == 0:
            raise ValueError("No chunks returned from chunk_text function.")

        Document.objects.filter(id=document_id).update(
            total_chunks=total_chunks,
            processed_chunks=0
        )

        # Split chunks into batches
        for i in range(0, total_chunks, BATCH_SIZE):
            batch = chunks[i:i+BATCH_SIZE]

            process_chunk_batch.delay(
                document_id=document_id,
                chunks_batch=batch,
                start_index=i,
                chunk_version=new_version,
                request_id=request_id,
            )

        # return {"status": "embedded", "document_id": doc.id}

    except SoftTimeLimitExceeded:
        logger.warning(f"Soft time limit exceeded for document {document_id}")
        try:
            rollback_incomplete_chunk_processing(document_id)
        except Document.DoesNotExist:
            pass

        doc.refresh_from_db()
        if doc.status not in ("ready", "extracted"):
            doc.status = "processing_delayed"
            doc.save(update_fields=["status"])
            logger.error(f"Document {document_id} marked as delayed")
        else:
            logger.info(f"Document {document_id} rolled back to previous version")
        
        raise
    
    except Exception as e:
        logger.exception(f"Error processing document {doc.original_file_name}: {e}")
        try:
            rollback_incomplete_chunk_processing(document_id)
        except Document.DoesNotExist:
            pass

        doc.refresh_from_db()
        if doc.status not in ("ready", "extracted"):
            doc.status = "error"
            doc.save(update_fields=["status"])
            logger.error(f"Document {document_id} marked as error")
        else:
            logger.info(f"Document {document_id} rolled back to previous version")

        return {"status": "failed", "document_id": doc.id}



def _process_chunk_batch_locked(document_id, chunks_batch, start_index, chunk_version, request_id):
    try:
        chunk_objects = [
            DocumentChunk(
                document_id=document_id,
                chunk_index=start_index + idx,
                text=chunk,
                embedding=None,
                chunk_version=chunk_version,
            )
            for idx, chunk in enumerate(chunks_batch)
        ]

        existing_count = DocumentChunk.objects.filter(
            document_id=document_id,
            chunk_version=chunk_version,
            chunk_index__gte=start_index,
            chunk_index__lt=start_index + len(chunks_batch),
            embedding__isnull=False,
        ).count()

        if existing_count == len(chunks_batch):
            sync_processed_chunks_and_status(document_id, chunk_version, request_id)
            return

        DocumentChunk.objects.filter(
            document_id=document_id,
            chunk_version=chunk_version,
            chunk_index__gte=start_index,
            chunk_index__lt=start_index + len(chunks_batch),
        ).delete()

        DocumentChunk.objects.bulk_create(chunk_objects, batch_size=BATCH_SIZE)

        texts = [c.text for c in chunk_objects]
        vectors = embed_texts(texts)

        for obj, vector in zip(chunk_objects, vectors):
            obj.embedding = vector

        DocumentChunk.objects.bulk_update(chunk_objects, ["embedding"], batch_size=BATCH_SIZE)

        DocumentChunk.objects.filter(
            document_id=document_id,
            chunk_index__gte=start_index,
            chunk_index__lt=start_index + len(chunks_batch),
            chunk_version=chunk_version,
        ).update(search_vector=SearchVector("text"))

        sync_processed_chunks_and_status(document_id, chunk_version, request_id)

    except Exception:
        logger.exception(
            "Chunk batch failed for document %s start index=%s version=%s",
            document_id,
            start_index,
            chunk_version,
        )
        try:
            rollback_incomplete_chunk_processing(document_id)
        except Document.DoesNotExist:
            pass
        raise


@shared_task(bind=True, max_retries=10)
def process_chunk_batch(self, document_id, chunks_batch, start_index, chunk_version, request_id=None):
    if request_id:
        from notes_buddy.core.middleware import _request_id
        _request_id.value = request_id

    row = Document.objects.filter(pk=document_id).values_list(
        "status", "current_chunk_version"
    ).first()

    if not row:
        return

    status, current_v = row

    if status != "processing_chunks" or current_v != chunk_version:
        logger.info(
            "Skipping batch for document %s (status=%s, current_version=%s, batch_version=%s)",
            document_id,
            status,
            current_v,
            chunk_version
        )
        return

    logger.info(f"Started for document {document_id} with batch size {len(chunks_batch)} and start index {start_index}")

    lock = _document_chunk_batch_lock(document_id)

    try:
        with lock:
            _process_chunk_batch_locked(
                document_id, chunks_batch, start_index, chunk_version, request_id
            )
    except LockError:
        logger.warning(
            "Chunk batch lock busy for document %s start_index=%s; (retry %s/%s)",
            document_id,
            start_index,
            self.request.retries,
            self.max_retries
        )

        try:
            raise self.retry(countdown=min(120, 2 ** (self.request.retries + 1)))
        except MaxRetriesExceededError:
            n = Document.objects.filter(
                id=document_id,
                status="processing_chunks",
                current_chunk_version=chunk_version
            ).update(status="processing_delayed")
            
            if n:
                logger.error(
                    "Document %s marked as delayed after max retries",
                    document_id
                )
            else:
                logger.warning(
                    "Lock retries exhausted for document %s but status no longer processing_chunks; not updating",
                    document_id
                )
            return

    except Exception as e:
        logger.exception(
            "Chunk batch failed for document %s start index=%s version=%s",
            document_id,
            start_index,
            chunk_version
        )

        try:
            rollback_incomplete_chunk_processing(document_id)
        except Document.DoesNotExist:
            pass
        raise


# Commented out because we are using process_chunk_batch in order to implement batching
# for large documents

"""@shared_task
def generate_embeddings_task(document_id, request_id=None):
    if request_id:
        from notes_buddy.core.middleware import _request_id
        _request_id.value = request_id

    logger.info(f"[generate_embeddings_task] Started for doc {document_id}")
    try:
        chunks = DocumentChunk.objects.filter(document_id=document_id).order_by("chunk_index")
        texts = [c.text for c in chunks]

        logger.info(f"[generate_embeddings_task] Found {len(texts)} chunks to embed")

        if not texts:
            logger.warning(f"[generate_embeddings_task] No chunks found for doc {document_id}")
            return False

        start = time.time()
        vectors = embed_texts(texts)
        logger.info(f"[generate_embeddings_task] Embeddings generated successfully",
                    extra={
                        "document_id": document_id,
                        "duration": round(time.time() - start, 2),
                        "chunks": len(texts)
                    })

        for chunk, vector in zip(chunks, vectors):
            chunk.embedding = vector
            # chunk.save(update_fields=["embedding"]) # causing softLimit exceeded error

        DocumentChunk.objects.bulk_update(chunks, ["embedding"])

        Document.objects.filter(id=document_id).update(status="embedded")
        logger.info(f"[generate_embeddings_task] Saved all embeddings for doc {document_id} in {round(time.time() - start, 2)} seconds")

        mark_document_ready.delay(document_id, request_id)
        return True

    except Exception as e:
        logger.exception(f"[generate_embeddings_task] Embedding generation failed for document {document_id}: {e}")
        return False"""

# Commented out because we are using process_chunk_batch in order to implement batching
# for large documents
"""@shared_task
def mark_document_ready(document_id, request_id=None):
    Document.objects.filter(id=document_id).update(status="ready")

    logger.info(f"[mark_document_ready] Document {document_id} marked as ready")

    generate_summary_task.delay(document_id, request_id)"""


@shared_task(bind=True)
def resume_document_processing(self, document_id, request_id=None):
    if request_id:
        from notes_buddy.core.middleware import _request_id
        _request_id.value = request_id

    doc = Document.objects.get(id=document_id)

    if not doc.extracted_text:
        raise ValueError(
            f"No extracted text available for document {document_id}"
        )

    process_extracted_document(
        doc=doc,
        text=doc.extracted_text,
        request_id=request_id,
    )