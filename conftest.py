"""Tests never touch real settings, a real model or the real database."""

import os
import tempfile

os.environ.update(
    LLM_PROVIDER="ollama", OLLAMA_BASE_URL="http://llm.invalid", OLLAMA_MODEL="test-model",
    LLM_ENV_FILE=os.devnull, DATA_DIR=tempfile.mkdtemp(prefix="assistant-test-"),
    API_KEY="", RATE_LIMIT_PER_MINUTE="0", CORS_ORIGINS="", ASSISTANT_TODAY="2026-06-23",
)

collect_ignore = ["test_demo.py"]   # a script that needs a running server and a model
