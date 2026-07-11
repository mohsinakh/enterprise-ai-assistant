#!/usr/bin/env bash
# Starts the Enterprise AI Assistant API.
# Assumes `ollama serve` is already running with the target model pulled.
set -euo pipefail

if ! curl -s -o /dev/null "${OLLAMA_BASE_URL:-http://localhost:11434}"; then
  echo "Ollama doesn't seem to be running at ${OLLAMA_BASE_URL:-http://localhost:11434}."
  echo "Start it first:  ollama serve"
  exit 1
fi

uvicorn main:app --reload --host 0.0.0.0 --port 8000
