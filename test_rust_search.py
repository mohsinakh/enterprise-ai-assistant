"""
The Rust knowledge base ranking must agree with the Python one.
Build it first with `make rust`; without it these tests are skipped.
"""

import json
import sys
from pathlib import Path

import pytest

from services.knowledge_service import rank_lowered

CRATE = Path(__file__).with_name("rust") / "kb-rank-rs"
sys.path.append(str(CRATE / "python"))
rust = pytest.importorskip("kb_rank_rs", reason="run `make rust` first", exc_type=ImportError)


def test_same_order_as_python_on_every_recorded_input():
    cases = [json.loads(line)["args"] for line in (CRATE / "inputs.jsonl").read_text().splitlines()]
    assert len(cases) > 100
    for args in cases:
        assert rust.rank_articles(*args) == rank_lowered(*args), args
