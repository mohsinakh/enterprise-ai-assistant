.PHONY: install run dev test lint format check docker-up docker-down ollama-setup

install:
	pip install -r requirements.txt

run:
	bash run.sh

dev:
	uvicorn main:app --reload --port 8000

test:
	pytest test_services.py test_api.py -v

test-unit:
	pytest test_services.py -v

test-api:
	pytest test_api.py -v

lint:
	pip install ruff --quiet && ruff check .

format:
	pip install ruff --quiet && ruff format .

check:
	@python -c "\
import ast, os; \
files=[os.path.join(r,f) for r,_,fs in os.walk('.') for f in fs if f.endswith('.py')]; \
errors=[fp for fp in files if not ast.parse(open(fp).read()) is None and False]; \
[ast.parse(open(fp).read()) for fp in files]; \
print(f'All {len(files)} .py files syntax-OK')"

docker-up:
	docker compose up -d
	@echo "Waiting for Ollama to start..."
	@sleep 5
	@docker exec ollama ollama pull llama3.1 || true
	@echo "Done. Open http://localhost:8000/docs"

docker-down:
	docker compose down

ollama-setup:
	ollama pull llama3.1
	@echo "Now run: ollama serve (Terminal 1) && make run (Terminal 2)"
