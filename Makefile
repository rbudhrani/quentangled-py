UV ?= uv
DOCS_OUT ?= docs/_build/html

.PHONY: help sync build docs test check

help:
	@printf '%s\n' \
		'make build  Build the native extension in place' \
		'make docs   Build the HTML documentation' \
		'make test   Build the extension and run the Python tests' \
		'make check  Run formatting, lint, and type checks'

sync:
	$(UV) sync --locked --group docs --no-install-project --inexact

build: sync
	$(UV) run --no-sync maturin develop --release --locked --skip-install

# Re-read API docstrings when the native extension changes.
docs: build
	$(UV) run --no-sync sphinx-build -E -W --keep-going -b html docs "$(DOCS_OUT)"

test: build
	$(UV) run --no-sync pytest -q -o pythonpath=python tests

check: sync
	cargo fmt --all -- --check
	cargo clippy --locked --lib -- -D warnings
	$(UV) run --no-sync ruff check python tests
	$(UV) run --no-sync ruff format --check python tests
	$(UV) run --no-sync ty check python tests
