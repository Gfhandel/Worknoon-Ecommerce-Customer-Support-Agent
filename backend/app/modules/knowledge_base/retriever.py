import math
import re
from typing import Dict, List, Tuple
from app.core.database import get_session
from app.modules.knowledge_base.ingestion import get_embedding_model
from app.modules.knowledge_base.models import KBChunk
from app.modules.knowledge_base.repository import KnowledgeBaseRepository
from app.modules.knowledge_base.schemas import SearchChunkDTO


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return dot / (norm1 * norm2)


def bm25_score(query_tokens: List[str], doc_tokens: List[str], avg_doc_len: float, k1: float = 1.5, b: float = 0.75) -> float:
    """Lightweight BM25 term frequency matching score."""
    if not query_tokens or not doc_tokens:
        return 0.0
    doc_len = len(doc_tokens)
    score = 0.0
    for q in query_tokens:
        tf = doc_tokens.count(q)
        if tf > 0:
            numerator = tf * (k1 + 1)
            denominator = tf + k1 * (1 - b + b * (doc_len / (avg_doc_len or 1.0)))
            score += numerator / denominator
    return score


async def hybrid_search(
    query: str,
    top_k: int = 5,
    rrf_k: int = 60,
) -> List[SearchChunkDTO]:
    """Pre-filtered (active_version) Hybrid pgvector + BM25 RRF Search."""
    query_vector: List[float] | None = None
    try:
        model = get_embedding_model()
        query_vector = [float(x) for x in next(model.embed([query]))]
    except Exception:
        query_vector = None

    vec_rank: Dict[str, int] = {}
    async with get_session() as session:
        repo = KnowledgeBaseRepository(session)
        active_version = await repo.get_active_version()
        candidate_chunks = await repo.list_active_chunks(version=active_version)
        if not candidate_chunks:
            return []

        dialect_name = session.bind.dialect.name if session.bind else ""
        if query_vector is not None and dialect_name == "postgresql":
            pg_ranked = await repo.vector_search_chunks(
                version=active_version,
                query_vector=query_vector,
                limit=max(top_k * 4, len(candidate_chunks)),
            )
            vec_rank = {rec.id: rank + 1 for rank, rec in enumerate(pg_ranked)}
        else:
            vector_scored: List[Tuple[float, KBChunk]] = []
            for c in candidate_chunks:
                sim = 0.0
                if query_vector is not None and c.embedding is not None:
                    sim = cosine_similarity(query_vector, c.embedding)
                vector_scored.append((sim, c))
            vector_scored.sort(key=lambda x: x[0], reverse=True)
            vec_rank = {rec.id: rank + 1 for rank, (_, rec) in enumerate(vector_scored)}

    # BM25 search rank
    q_tokens = [t.lower() for t in re.findall(r"\w+", query) if len(t) > 2]
    all_doc_tokens = {c.id: [t.lower() for t in re.findall(r"\w+", f"{c.title} {c.content}")] for c in candidate_chunks}
    avg_len = sum(len(toks) for toks in all_doc_tokens.values()) / max(len(candidate_chunks), 1)

    bm25_scored: List[Tuple[float, KBChunk]] = []
    for c in candidate_chunks:
        b_score = bm25_score(q_tokens, all_doc_tokens[c.id], avg_len)
        bm25_scored.append((b_score, c))

    bm25_scored.sort(key=lambda x: x[0], reverse=True)
    bm25_rank: Dict[str, int] = {rec.id: rank + 1 for rank, (_, rec) in enumerate(bm25_scored)}

    # Reciprocal Rank Fusion
    rrf_scores: List[Tuple[float, KBChunk]] = []
    for c in candidate_chunks:
        r_vec = vec_rank.get(c.id, len(candidate_chunks) + 1)
        r_bm25 = bm25_rank.get(c.id, len(candidate_chunks) + 1)
        score = (1.0 / (rrf_k + r_vec)) + (1.0 / (rrf_k + r_bm25))
        rrf_scores.append((score, c))

    rrf_scores.sort(key=lambda x: x[0], reverse=True)
    top_results = rrf_scores[:top_k]

    return [
        SearchChunkDTO(
            chunk_id=c.id,
            document_id=c.document_id,
            title=c.title,
            content=c.content,
            version=c.version,
            score=round(score, 4),
            citation=f"[{c.title} ({c.version}) - {c.id}]",
        )
        for score, c in top_results
    ]
