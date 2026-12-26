"""Writes kb-rank-rs/inputs.jsonl, the hand-chosen cases for `rust-anything record --inputs`."""

import json
import os
import random

from bench_kb import QUERIES, REAL, synthetic

ODD = ["ΟΔΟΣ", "οδος", "ΣΑΣ Σ", "aΣ.b", "İstanbul", "i̇stanbul", "straße", "STRASSE", "ẞ", "K", "ﬁ", "Dž",
       "\ua7cbx", "ɤx", "A\ua7cbΣ", "AΣ\ua7cbB", "\u0295Σ", "A\U0001171eΣ", "\u1c89", "\U00010d50", "Ა", "Ꭰ",
       "a\x1cb", "a\x1fb", "a\x85b", "a\u200bb", "a\u3000b", "a\u2028b", "\x00", "a\x00b", "é", "e\u0301", "👩‍💻", "𝐀", "𐐀"]


def case(articles: list[dict], query: str) -> dict:
    # Real articles hold contact addresses; recordings only get example.com.
    contents = [a["content"].replace("acme.com", "example.com") for a in articles]
    return {"fn": "rank_articles",
            "args": [[a["title"].lower() for a in articles], [a["tags"] for a in articles],
                     [c.lower() for c in contents], query.lower().split()]}


def main() -> None:
    rng = random.Random(11)
    words = sorted({w.replace("acme.com", "example.com") for a in REAL for w in (a["title"] + " " + a["content"]).split()} | {t for a in REAL for t in a["tags"]})
    cases = [case(REAL, q) for q in QUERIES + ["", "   ", "IT", "a", "VPN vpn Vpn", "e o", "→", "password " * 20]]
    cases += [case(REAL, " ".join(rng.choices(words, k=rng.randint(1, 6))).upper()) for _ in range(15)]
    many = synthetic(16)                                  # few distinct scores, so many ties
    cases += [case(many, " ".join(rng.choices(words, k=rng.randint(1, 3)))) for _ in range(6)]
    for _ in range(150):                                  # odd characters in every position
        def text(k: int) -> str:
            return rng.choice([" ", "", "\x1d", "\u2003"]).join(rng.choices(ODD, k=rng.randint(0, k)))
        articles = [{"title": text(4), "tags": [text(2) for _ in range(rng.randint(0, 3))], "content": text(6)}
                    for _ in range(rng.randint(0, 5))]
        cases.append(case(articles, text(3)))
    cases.append({"fn": "rank_articles", "args": [["vpn", "vpn"], [[]], ["vpn", "vpn", "vpn"], ["vpn"]]})
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb-rank-rs", "inputs.jsonl")
    with open(path, "w", encoding="utf-8") as out:
        out.writelines(json.dumps(c) + "\n" for c in cases)
    print(f"{len(cases)} cases -> {path}")


if __name__ == "__main__":
    main()
