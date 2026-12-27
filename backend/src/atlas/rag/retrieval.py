import math
import re
from collections import Counter

from atlas.rag.chunking import TextChunk
from atlas.rag.store import SearchResult

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "can",
    "do",
    "for",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "my",
    "of",
    "the",
    "to",
    "what",
    "when",
    "where",
    "with",
}

QUERY_EXPANSIONS: dict[str, tuple[str, ...]] = {
    "account": ("profile", "user id"),
    "broken": ("damaged", "faulty", "malfunctioning"),
    "connect": ("connection", "access", "join"),
    "damaged": ("broken", "faulty", "defective"),
    "forgot": ("reset", "recover"),
    "get into": ("sign in", "login", "access"),
    "mail": ("email", "work account"),
    "login": ("sign in", "authentication", "account access"),
    "money back": ("refund", "reimburse", "return payment"),
    "password": ("credential", "passcode"),
    "phone": ("mobile", "device"),
    "reclaim": ("refund", "reimburse", "money back"),
    "replace": ("replacement", "exchange", "new item"),
    "sign-on": ("single sign on", "sso", "authentication"),
    "sign in": ("login", "authentication", "account access"),
    "network": ("vpn", "virtual private network", "remote access"),
    "vpn": ("virtual private network", "remote access"),
}
MIN_RERANK_SCORE_RATIO = 0.8


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in TOKEN_PATTERN.findall(text.casefold())
        if token not in STOP_WORDS
    ]


def rewrite_query(query: str) -> str:
    """Expand common Atlas support phrasing into corpus vocabulary."""
    normalized = query.casefold()
    expansions = [
        expansion
        for phrase, values in QUERY_EXPANSIONS.items()
        if phrase in normalized
        for expansion in values
    ]
    return " ".join(dict.fromkeys([query, *expansions]))


def bm25_scores(
    query: str,
    documents: list[str],
    k1: float = 1.5,
    b: float = 0.75,
) -> list[float]:
    if not documents:
        return []

    tokenized_documents = [tokenize(document) for document in documents]
    document_frequencies: Counter[str] = Counter()

    for tokens in tokenized_documents:
        document_frequencies.update(set(tokens))

    average_length = (
        sum(map(len, tokenized_documents)) / len(tokenized_documents)
    )
    query_terms = set(tokenize(query))
    scores: list[float] = []

    for tokens in tokenized_documents:
        frequencies = Counter(tokens)
        score = 0.0

        for term in query_terms:
            frequency = frequencies[term]

            if not frequency:
                continue

            document_frequency = document_frequencies[term]
            inverse_document_frequency = math.log(
                1
                + (
                    len(documents)
                    - document_frequency
                    + 0.5
                )
                / (document_frequency + 0.5)
            )
            length_normalization = (
                frequency
                * (k1 + 1)
                / (
                    frequency
                    + k1
                    * (
                        1
                        - b
                        + b * len(tokens) / max(average_length, 1)
                    )
                )
            )
            score += inverse_document_frequency * length_normalization

        scores.append(score)

    return scores


def hybrid_rerank(
    query: str,
    vector_results: list[SearchResult],
    chunks: list[TextChunk],
    limit: int,
    candidate_limit: int,
    retrieval_query: str,
    rerank: bool,
) -> list[tuple[SearchResult, float]]:
    if limit < 1:
        return []

    lexical_scores = bm25_scores(
        retrieval_query,
        [chunk.text for chunk in chunks],
    )

    lexical_ranked = sorted(
        (
            (chunk, score)
            for chunk, score in zip(chunks, lexical_scores, strict=True)
            if score > 0
        ),
        key=lambda item: (-item[1], item[0].id),
    )[:candidate_limit]
    vector_ranked = vector_results[:candidate_limit]

    result_by_id: dict[str, SearchResult] = {
        result.id: result
        for result in vector_ranked
    }
    lexical_rank_by_id = {
        chunk.id: (rank, score)
        for rank, (chunk, score) in enumerate(lexical_ranked, start=1)
    }
    vector_rank_by_id = {
        result.id: rank
        for rank, result in enumerate(vector_ranked, start=1)
    }

    for chunk, _ in lexical_ranked:
        result_by_id.setdefault(
            chunk.id,
            SearchResult(
                id=chunk.id,
                text=chunk.text,
                metadata=chunk.metadata,
                distance=1.0,
            ),
        )

    maximum_lexical_score = max(
        (score for _, score in lexical_ranked),
        default=0.0,
    )
    retrieval_query_terms = set(tokenize(retrieval_query))
    query_terms = set(tokenize(query))
    reranked: list[tuple[SearchResult, float]] = []

    for chunk_id, result in result_by_id.items():
        vector_rank = vector_rank_by_id.get(chunk_id)
        lexical_rank, lexical_score = lexical_rank_by_id.get(
            chunk_id,
            (None, 0.0),
        )
        vector_score = max(0.0, min(1.0, 1.0 - result.distance))

        if lexical_score == 0 and vector_score < 0.35:
            continue

        reciprocal_rank_score = (
            (1 / (60 + vector_rank) if vector_rank else 0.0)
            + (1 / (60 + lexical_rank) if lexical_rank else 0.0)
        )
        lexical_strength = (
            lexical_score / maximum_lexical_score
            if maximum_lexical_score
            else 0.0
        )
        chunk_terms = set(tokenize(result.text))
        original_query_coverage = (
            len(query_terms & chunk_terms) / len(query_terms)
            if query_terms
            else 0.0
        )
        expanded_query_coverage = (
            len(retrieval_query_terms & chunk_terms)
            / len(retrieval_query_terms)
            if retrieval_query_terms
            else 0.0
        )
        title_terms = set(tokenize(str(result.metadata.get("title", ""))))
        title_coverage = (
            len(query_terms & title_terms) / len(query_terms)
            if query_terms
            else 0.0
        )
        if rerank:
            combined_score = (
                0.45 * (reciprocal_rank_score / (2 / 61))
                + 0.30 * lexical_strength
                + 0.15 * original_query_coverage
                + 0.07 * expanded_query_coverage
                + 0.03 * title_coverage
            )
        else:
            combined_score = min(
                1.0,
                reciprocal_rank_score / (2 / 61),
            )
        reranked.append((result, min(1.0, combined_score)))

    ordered = sorted(
        reranked,
        key=lambda item: (-item[1], item[0].id),
    )
    if ordered and rerank:
        relevance_floor = ordered[0][1] * MIN_RERANK_SCORE_RATIO
        ordered = [
            item
            for item in ordered
            if item[1] >= relevance_floor
        ]

    unique_documents: list[tuple[SearchResult, float]] = []
    seen_documents: set[str] = set()

    for result, score in ordered:
        document_id = str(result.metadata.get("document_id", result.id))

        if document_id in seen_documents:
            continue

        seen_documents.add(document_id)
        unique_documents.append((result, score))

        if len(unique_documents) == limit:
            break

    return unique_documents
