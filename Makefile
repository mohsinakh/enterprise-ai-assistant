.PHONY: install run dev test demo docker-up docker-down

install:
	python3 -m venv venv
	venv/bin/pip install -r requirements-dev.txt

run:
	bash run.sh

dev:
	bash run.sh --reload

test:
	venv/bin/python -m pytest -q

# Needs a running server. Asks 16 real questions, about 35 model calls.
demo:
	venv/bin/python test_demo.py

docker-up:
	docker compose up -d --build

docker-down:
	docker compose down
