# Contributing to AgentArena

Thanks for contributing! Keep changes focused, avoid introducing unnecessary dependencies, and do not commit secrets or local runtime files.

## Local Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # optional; defaults to SQLite (./agentarena.db)
uvicorn app.main:app --port 8010
```

Open `/` for the main UI and `/results` for benchmark results (`/dashboard` aliases `/results`).

## Running Tests, Lint, and Coverage

Configuration lives in `pyproject.toml` (config-only; this repository is not a packaged distribution).

```bash
# Run the test suite
python -m pytest tests -q

# Run tests with coverage for app/
python -m pytest tests -q --cov=app --cov-report=term-missing

# Lint app/, tests/, and scripts/ (benchmarks/ is excluded)
ruff check .
```

## Adding a Benchmark Task

`scripts/generate_benchmarks.py` generates and overwrites only the original 10 benchmark tasks. Add new tasks directly under `benchmarks/<slug>/` (there are currently 18 tasks).

Required layout for `benchmarks/<slug>/`:

```text
benchmarks/<slug>/
  task.json
  starter/
    app.py
  solution/
    app.py
  tests/
    test_hidden.py
    test_regression.py
```

### `task.json` schema

Include all of the following keys:

- `id`: unique slug matching the directory name (`<slug>`)
- `name`: short human-readable task title
- `category`: task category label
- `difficulty`: difficulty level (e.g., `easy`, `medium`, `hard`)
- `description`: concise task prompt shown to agents
- `requirements`: list of functional requirement strings
- `acceptance_criteria`: list of acceptance criteria strings
- `max_execution_seconds`: per-task timeout in seconds (e.g., `120`)

### Starter, solution, and tests

- `starter/app.py`: incomplete or buggy implementation; keep the public function signatures stable.
- `solution/app.py`: reference implementation used by the synthetic `reference` provider.
- `tests/test_hidden.py`: hidden acceptance suite; name acceptance test functions `test_accept_*` so the evaluator can score compliance separately.
- `tests/test_regression.py`: regression tests covering previously passing behavior.

Before opening a PR, verify that:

1. `solution/app.py` passes all tests in both `tests/test_hidden.py` and `tests/test_regression.py`.
2. `starter/app.py` fails at least one test in `tests/test_hidden.py`.

You can check against temporary directories so you do not pollute `benchmarks/`:

```bash
PYTHONPATH=benchmarks/<slug>/solution python -m pytest benchmarks/<slug>/tests -q
PYTHONPATH=benchmarks/<slug>/starter  python -m pytest benchmarks/<slug>/tests/test_hidden.py -q
```

## Code Style

- `ruff check .` must pass for `app/`, `tests/`, and `scripts/`.
- `benchmarks/` is excluded via `extend-exclude` in `pyproject.toml` because starter/solution code is intentionally compact.
- Current Ruff rules (`select = ["E", "F", "W"]`, `ignore = ["E501"]`, `line-length = 120`, `target-version = "py312"`) are configured in `pyproject.toml`.

## Pull Request Expectations

- Keep PRs small and scoped to one change or benchmark task.
- Make sure `ruff check .` and `python -m pytest tests -q --cov=app --cov-report=term-missing` pass (matching `.github/workflows/tests.yml`).
- Update tests when changing behavior under `app/`.
- Confirm `git status` does not include `.env`, `*.db`, `data/`, `.coverage`, `htmlcov/`, or cache directories.

## Free / No-Secret Rules

- AgentArena never accepts or stores secret **values** in the database or repository.
- Provider configurations record only the environment variable **name** in `auth_env_var` (for example, `ANTHROPIC_API_KEY`) to pass through at run time. Only a boolean indicating whether that variable is set is ever reported.
- Do not commit API keys, tokens, credentials, or `.env` files.
- Tests and core workflows must run without paid APIs or external agent binaries (using the built-in `reference` and `manual` providers).
