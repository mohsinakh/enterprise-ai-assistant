"""
Knowledge Base Service — searchable internal FAQ / runbook store.
Production swap: replace with Elasticsearch, Confluence API, or a vector DB + embeddings.

Current implementation: TF-IDF-style keyword scoring (no ML deps required).
"""

import logging
import os
import sys
from pathlib import Path

from data.mock_data import KB_ARTICLES


def rank_lowered(titles: list[str], tags: list[list[str]], contents: list[str], words: list[str]) -> list[int]:
    """
    Positions of the articles that match, best score first, ties in article order.
    Titles, contents and query words are lowercase. rust/ holds a port of this function.
    """
    query = set(words)
    scores = []
    for title, article_tags, content in zip(titles, tags, contents):
        score = len(query & set(title.split())) * 3          # title hits weighted higher
        score += sum(1 for t in article_tags if any(w in t for w in query)) * 2
        score += sum(1 for w in query if w in content)
        scores.append(score)
    return sorted((i for i, score in enumerate(scores) if score), key=lambda i: -scores[i])


def _pick_ranker():
    """The Python function above, or its Rust port when KB_RANKER=rust and the port is built."""
    if os.getenv("KB_RANKER") == "rust":
        sys.path.append(str(Path(__file__).parents[1] / "rust" / "kb-rank-rs" / "python"))
        try:
            from kb_rank_rs import rank_articles
            return rank_articles
        except ImportError as exc:
            logging.getLogger(__name__).warning("KB_RANKER=rust is ignored, ranking in Python: %s", exc)
    return rank_lowered


rank = _pick_ranker()


def _rank(articles: list[dict], query: str) -> list[dict]:
    args = (
        [a["title"].lower() for a in articles], [a["tags"] for a in articles],
        [a["content"].lower() for a in articles], query.lower().split(),
    )
    try:
        order = rank(*args)
    except TypeError:   # half of a surrogate pair, which Rust text cannot hold
        order = rank_lowered(*args)
    return [articles[i] for i in order]


def search_knowledge_base(query: str, category: str | None = None, top_k: int = 3) -> dict:
    """
    Search KB articles by keyword relevance.
    Returns top_k most relevant articles.
    """
    if not query.strip():
        return {"error": "Query cannot be empty.", "results": []}

    articles = KB_ARTICLES
    if category:
        articles = [a for a in articles if a["category"] == category]

    top = _rank(articles, query)[:top_k]
    if not top:
        return {
            "query":   query,
            "count":   0,
            "results": [],
            "message": "No KB articles matched your query. Try different keywords or contact IT support.",
        }

    return {
        "query":   query,
        "count":   len(top),
        "results": [
            {
                "id":         a["id"],
                "title":      a["title"],
                "category":   a["category"],
                "content":    a["content"],
                "tags":       a["tags"],
                "updated_at": a["updated_at"],
            }
            for a in top
        ],
    }


def get_kb_article(article_id: str) -> dict:
    """Fetch a specific KB article by ID."""
    article_id = article_id.upper()
    for a in KB_ARTICLES:
        if a["id"] == article_id:
            return a
    return {"error": f"Article {article_id} not found.", "valid_ids": [a["id"] for a in KB_ARTICLES]}


def list_kb_categories() -> dict:
    """List all KB categories with article counts."""
    cats: dict[str, int] = {}
    for a in KB_ARTICLES:
        cats[a["category"]] = cats.get(a["category"], 0) + 1
    return {"categories": cats, "total_articles": len(KB_ARTICLES)}
