"""The unit that is ported to Rust: rank KB articles for a query.

This is the Python original. It calls the app's own `rank_lowered`, so the recording that the Rust port
is checked against always comes from the code the app runs by default.
"""

import os
import sys
import tempfile

# Importing the app must not open its real database or read any env file.
os.environ.update(
    KB_RANKER="python", LLM_PROVIDER="ollama", LLM_ENV_FILE=os.devnull,
    DATA_DIR=os.path.join(tempfile.gettempdir(), "kb-rank"),
)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from services.knowledge_service import rank_lowered  # noqa: E402


def rank_articles(titles: list[str], tags: list[list[str]], contents: list[str], words: list[str]) -> list[int]:
    """Positions of the articles that match, best score first, ties in article order."""
    return rank_lowered(titles, tags, contents, words)
