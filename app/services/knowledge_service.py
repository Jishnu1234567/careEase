import math
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge_chunk import KnowledgeChunk
from app.services.gemini_service import GeminiServiceError, embed_text


STOP_WORDS = {
    "the", "and", "for", "with", "you", "your", "are", "can", "how",
    "what", "where", "when", "who", "does", "from", "this", "that", "have",
    "tell", "please", "about", "into", "which", "would", "could", "should",
    "want", "need", "help", "know", "find", "give", "show", "me", "my",
}

SYNONYMS = {
    "doctor": "physician", "doctors": "physician", "physicians": "physician",
    "appointment": "visit", "appointments": "visit", "book": "schedule",
    "booking": "schedule", "booked": "schedule", "cancel": "cancellation",
    "cancelled": "cancellation", "canceled": "cancellation", "reschedule": "change",
    "rescheduling": "change", "timing": "availability", "timings": "availability",
    "hours": "availability", "available": "availability", "availability": "availability",
    "specialist": "specialty", "specialists": "specialty", "department": "department",
    "departments": "department", "token": "queue", "tokens": "queue", "waiting": "queue",
}


def split_into_chunks(text: str, words_per_chunk: int = 400, overlap_words: int = 50):
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + words_per_chunk, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap_words
    return chunks


def create_knowledge_chunks(
    db: Session,
    title: str,
    content: str,
    category: str = "general",
    source: str | None = None,
):
    chunks = split_into_chunks(content)
    if not chunks:
        raise ValueError("Knowledge content cannot be empty.")

    records = []
    for chunk in chunks:
        vector = embed_text(chunk, "RETRIEVAL_DOCUMENT")
        records.append(
            KnowledgeChunk(
                title=title.strip(),
                category=category.strip().lower(),
                source=source.strip() if source else None,
                content=chunk,
                embedding=vector,
                is_active=True,
            )
        )
    try:
        db.add_all(records)
        db.commit()
        for record in records:
            db.refresh(record)
        return records
    except Exception:
        db.rollback()
        raise


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(a * a for a in left))
    norm_right = math.sqrt(sum(b * b for b in right))
    if not norm_left or not norm_right:
        return 0.0
    return dot / (norm_left * norm_right)


def _normalize_terms(text: str) -> list[str]:
    terms = []
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        if len(token) <= 2 or token in STOP_WORDS:
            continue
        token = SYNONYMS.get(token, token)
        if len(token) > 4 and token.endswith("s"):
            token = token[:-1]
        terms.append(token)
    return terms


def _lexical_score(
    query: str,
    content: str,
    corpus_terms: list[list[str]] | None = None,
) -> float:
    """Small BM25-style score normalized by query coverage (no extra search service)."""
    query_terms = _normalize_terms(query)
    document_terms = _normalize_terms(content)
    if not query_terms or not document_terms:
        return 0.0
    corpus_terms = corpus_terms or [document_terms]
    document_frequency = {
        term: sum(term in set(doc) for doc in corpus_terms)
        for term in set(query_terms)
    }
    average_length = sum(map(len, corpus_terms)) / max(len(corpus_terms), 1)
    frequencies = {}
    for term in document_terms:
        frequencies[term] = frequencies.get(term, 0) + 1
    total, ideal = 0.0, 0.0
    length = len(document_terms)
    for term in set(query_terms):
        df = document_frequency[term]
        idf = math.log(1 + (len(corpus_terms) - df + 0.5) / (df + 0.5))
        ideal += idf
        frequency = frequencies.get(term, 0)
        if not frequency:
            continue
        k1, b = 1.5, 0.75
        denominator = frequency + k1 * (1 - b + b * length / max(average_length, 1))
        total += idf * frequency * (k1 + 1) / denominator
    return min(total / ideal, 1.0) if ideal else 0.0


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    limit: int = 4,
    min_score: float = 0.16,
    max_per_document: int = 2,
):
    records = db.execute(
        select(KnowledgeChunk)
        .where(KnowledgeChunk.is_active.is_(True))
        .order_by(KnowledgeChunk.id.desc())
        .limit(500)
    ).scalars().all()
    if not records:
        return []

    try:
        query_vector = embed_text(query, "RETRIEVAL_QUERY")
    except GeminiServiceError:
        query_vector = None
    corpus_terms = [_normalize_terms(record.content) for record in records]
    ranked = []
    for index, record in enumerate(records):
        lexical = _lexical_score(query, record.content, corpus_terms)
        if query_vector is not None and record.embedding:
            cosine = max(0.0, min(_cosine_similarity(query_vector, record.embedding), 1.0))
            score = 0.72 * cosine + 0.28 * lexical
        else:
            score = lexical
        if score >= min_score:
            ranked.append((score, record))
    ranked.sort(key=lambda item: (-item[0], -item[1].id))
    selected, per_document = [], {}
    for _, record in ranked:
        per_document[record.title] = per_document.get(record.title, 0) + 1
        if per_document[record.title] <= max_per_document:
            selected.append(record)
        if len(selected) >= limit:
            break
    return selected


def list_knowledge_chunks(db: Session, limit: int = 100, offset: int = 0):
    return db.execute(
        select(KnowledgeChunk)
        .order_by(KnowledgeChunk.title, KnowledgeChunk.id)
        .limit(limit)
        .offset(offset)
    ).scalars().all()


def update_knowledge_chunk_status(db: Session, chunk_id: int, is_active: bool):
    chunk = db.get(KnowledgeChunk, chunk_id)
    if chunk is None:
        raise ValueError("Knowledge chunk not found.")
    try:
        chunk.is_active = is_active
        db.commit()
        db.refresh(chunk)
        return chunk
    except Exception:
        db.rollback()
        raise
