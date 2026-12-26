"""Python against Rust by article count, through search_knowledge_base as the app calls it.

usage: bench_scale.py [articles ...]     (default: 8 100 1000 10000 100000)

"Rust call" is the call into Rust alone, "crossing" the part of it that only copies the articles
from Python into Rust. Each time is the best of several rounds over the same six queries.
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb-rank-rs", "python"))

from bench_kb import QUERIES, REAL, ks, synthetic  # noqa: E402
from kb_rank_rs import rank_articles  # noqa: E402


def best_ms(run) -> float:
    """Milliseconds per query, best of the rounds that fit in about two seconds (at least three)."""
    rounds, end = [], time.perf_counter() + 2
    while len(rounds) < 3 or time.perf_counter() < end:
        start = time.perf_counter()
        for q in QUERIES:
            run(q)
        rounds.append((time.perf_counter() - start) * 1000 / len(QUERIES))
    return min(rounds)


print(f"{'articles':>8} {'Python ms':>10} {'Rust ms':>9} {'faster':>7} {'Rust call':>10} {'crossing':>9}")
for n in [int(a) for a in sys.argv[1:]] or [8, 100, 1000, 10_000, 100_000]:
    ks.KB_ARTICLES = REAL if n == len(REAL) else synthetic(n)
    titles, tags, contents = ([a[k] for a in ks.KB_ARTICLES] for k in ("title", "tags", "content"))
    titles, contents = [t.lower() for t in titles], [c.lower() for c in contents]
    ks.rank = ks.rank_lowered
    expected = [ks.search_knowledge_base(q, top_k=n) for q in QUERIES]
    python = best_ms(ks.search_knowledge_base)
    ks.rank = rank_articles
    assert [ks.search_knowledge_base(q, top_k=n) for q in QUERIES] == expected, "Rust and Python differ"
    rust = best_ms(ks.search_knowledge_base)
    call = best_ms(lambda q: rank_articles(titles, tags, contents, q.lower().split()))
    crossing = best_ms(lambda q: rank_articles([], tags, contents, []) + rank_articles(titles, [], [], []))
    print(f"{n:>8} {python:>10.4f} {rust:>9.4f} {python / rust:>6.1f}x {call:>10.4f} {crossing:>9.4f}", flush=True)
