.PHONY: install run dev test demo rust rust-bench docker-up docker-down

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

# Optional: the Rust search ranking. Use it with KB_RANKER=rust.
RUST_LIB = rust/kb-rank-rs/target/release/libkb_rank_rs
rust:
	cargo build --release --locked --features python-module --manifest-path rust/kb-rank-rs/Cargo.toml
	cp $(RUST_LIB).$$([ "$$(uname)" = Darwin ] && echo dylib || echo so) rust/kb-rank-rs/python/kb_rank_rs/_native.abi3.so

rust-bench: rust
	venv/bin/python rust/bench_scale.py

docker-up:
	docker compose up -d --build

docker-down:
	docker compose down
