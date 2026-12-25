#!/usr/bin/env bash
# Starts the assistant at http://localhost:8000.
#   bash run.sh            normal
#   bash run.sh --reload   restart when code changes
# HOST and PORT change the address. Only this computer can connect by default;
# set API_KEY before opening it to others with HOST=0.0.0.0.
set -euo pipefail
cd "$(dirname "$0")"
[ -x venv/bin/python ] && PATH="$PWD/venv/bin:$PATH"

# config.py reads .env and the shared LLM env file, and explains what is missing.
settings=$(python -c 'import config; print(config.LLM_PROVIDER, config.LLM_BASE_URL)')
read -r provider url <<< "$settings"

if [ "$provider" = "ollama" ] && ! curl -s -o /dev/null "$url"; then
  echo "Ollama is not running at $url."
  echo "Start it with 'ollama serve', or set LLM_PROVIDER=groq in .env."
  exit 1
fi

exec python -m uvicorn main:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8000}" "$@"
