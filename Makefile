# One interpreter for every target: the repo's venv when there is one, else
# whatever `python` is (CI installs into the image's own).
PY ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python)

.PHONY: gates format lint types test dist

# What CI runs, one target per step, in the order they red.
gates: format lint types test

format: ## Formatting, read-only: a hunk is a red, never a rewrite
	$(PY) -m ruff format --check .

lint: ## Every rule in pyproject.toml
	$(PY) -m ruff check .

types: ## mypy, strict
	$(PY) -m mypy dj_spellbook

test: ## The package's own tests, on in-memory SQLite
	$(PY) -m django test --settings tests.settings

# What gets uploaded. The wheel is built from the source archive; each is installed
# alone into a fresh venv and the tests run from a copy, away from the repo's
# package. A stale egg-info would hand setuptools the old file list, so it goes first.
dist: ## Build the wheel and the source archive into dist/ and test an install of each
	rm -rf dist build dj_spellbook.egg-info && uv build -q -o dist
	for built in dist/*.whl dist/*.tar.gz; do \
		echo "testing $$built"; rm -rf dist/check && mkdir dist/check \
		&& cp -r tests README.md pyproject.toml dist/check && uv venv -q dist/check/.venv \
		&& uv pip install -q -p dist/check/.venv/bin/python "$$built" \
		&& (cd dist/check && .venv/bin/python -m django test --settings tests.settings tests tests.installed) \
		|| exit 1; \
	done; rm -rf dist/check
