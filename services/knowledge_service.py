"""
Knowledge Base Service — searchable internal FAQ / runbook store.
Production swap: replace with Elasticsearch, Confluence API, or a vector DB + embeddings.

Current implementation: TF-IDF-style keyword scoring (no ML deps required).
"""

from data.mock_data import KB_ARTICLES


def _score(article: dict, query: str) -> int:
    """Simple relevance score: count keyword hits in title, tags, content."""
    q_words = set(query.lower().split())
    score   = 0
    title_words = set(article["title"].lower().split())
    score += len(q_words & title_words) * 3          # title hits weighted higher
    score += sum(1 for t in article["tags"] if any(w in t for w in q_words)) * 2
    score += sum(1 for w in q_words if w in article["content"].lower())
    return score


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

    scored = [(a, _score(a, query)) for a in articles]
    scored = [(a, s) for a, s in scored if s > 0]   # drop zero-score results
    scored.sort(key=lambda x: x[1], reverse=True)

    top    = [a for a, _ in scored[:top_k]]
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
