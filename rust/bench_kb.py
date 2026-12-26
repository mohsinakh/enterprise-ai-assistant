"""Workload for `rust-anything worth-it` / `profile`: the real KB search, no LLM and no network.

usage: bench_kb.py [articles] [queries]     (articles=0 keeps the project's own 8)
"""

import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kb_rank  # noqa: E402,F401  (first: it keeps the app away from its real database and env files)
import services.knowledge_service as ks  # noqa: E402

QUERIES = [
    "password reset", "vpn setup remote", "how do I request annual leave",
    "deployment rollback runbook", "expense policy for travel meals", "xyznonexistent",
]


def synthetic(n: int) -> list[dict]:
    """n articles shaped like the real ones: words re-drawn from the real articles, seeded."""
    rng = random.Random(7)
    words = [w for a in REAL for w in a["content"].split()]
    titles = [w for a in REAL for w in a["title"].split()]
    tags = [t for a in REAL for t in a["tags"]]
    size = sum(len(a["content"].split()) for a in REAL) // len(REAL)
    return [
        {
            "id": f"KB-{i:06d}", "title": " ".join(rng.choices(titles, k=5)),
            "category": rng.choice(REAL)["category"], "content": " ".join(rng.choices(words, k=size)),
            "tags": rng.choices(tags, k=4), "updated_at": "2026-05-10",
        }
        for i in range(n)
    ]


REAL = list(ks.KB_ARTICLES)

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    queries = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    if n:
        ks.KB_ARTICLES = synthetic(n)
    start = time.perf_counter()
    for i in range(queries):
        ks.search_knowledge_base(QUERIES[i % len(QUERIES)])
    ms = (time.perf_counter() - start) * 1000 / queries
    print(f"{len(ks.KB_ARTICLES)} articles: {ms:.4f} ms per search ({queries} searches)")
