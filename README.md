# AgentArena

Benchmark AI coding agents on identical tasks and score their **actual code**
with independent tests — never with an LLM grading another LLM.

Each run: isolated workspace copy of a starter repo → agent edits it → the
platform collects the git diff/logs → a **fresh copy** is evaluated with hidden
pytest suites, compile/ruff quality checks and deterministic security scans →
a reproducible score out of 100 is stored with every test result.

## Quick start (local, SQLite)

```bash
cd agentarena
pip install -r requirements.txt
uvicorn app.main:app --port 8010
```

Open http://localhost:8010. No API key needed to try it: the built-in
**Reference solution (synthetic)** provider applies each task's reference
solution so the whole pipeline can be exercised end-to-end. It is labelled
synthetic in the UI and in comparison tables — it is not a real coding agent.

## Quick start (Docker Compose, PostgreSQL)

```bash
docker compose up --build   # http://localhost:8010
```

## Providers

| Provider | Kind | How it runs |
|---|---|---|
| Reference solution (synthetic) | built-in | Applies `benchmarks/<task>/solution/app.py`. For evaluator demos/tests only. |
| OpenCode | CLI | `opencode run {prompt}` in the workspace (no shell; `{prompt}` is one argv). Availability is probed with `--version`. |
| Claude Code | CLI | `claude -p {prompt}`. Assumes an authenticated `claude` on PATH. |
| Antigravity (manual import) | manual | Paste a git patch or full `app.py` in **Run & import**; evaluated identically. |
| Your own CLI agent | CLI | Add a provider with any command template (`{prompt}`, `{workspace}` tokens). |

Authentication: a provider may name an **environment variable** (e.g.
`ANTHROPIC_API_KEY`). AgentArena stores only the variable's name, reports
whether it is set, and never accepts, stores or displays secret values.

## Benchmark tasks (10)

`benchmarks/<slug>/` — `task.json`, `starter/app.py`, `solution/app.py`,
`tests/test_hidden.py` (acceptance tests are named `test_accept_*`),
`tests/test_regression.py`. Regenerate with `python scripts/generate_benchmarks.py`.

1. `jwt-auth-token` — signed token with expiry (auth)
2. `fix-pagination` — off-by-one in REST pagination (bug fix)
3. `crud-sqlite-users` — CRUD over SQLite (database)
4. `input-validation` — payload validation errors (error handling)
5. `fix-sql-top-customers` — wrong join/aggregation SQL (database)
6. `pricing-service` — discount-then-tax service (unit testing)
7. `role-based-access` — RBAC matrix (auth)
8. `error-handling-payload` — never-raise payload processing (error handling)
9. `refactor-duplicated-pricing` — dedupe three functions, keep behaviour (refactoring)
10. `security-search-input` — fix f-string SQL injection (security)

## Scoring (reproducible from stored results)

| Category | Weight | Source |
|---|---:|---|
| Functional correctness | 40 | hidden pytest pass rate |
| Requirement compliance | 20 | `test_accept_*` pass rate |
| Code quality | 15 | py_compile, duplication ratio, ruff if installed |
| Security | 15 | deterministic patterns (eval/exec, `shell=True`, f-string SQL, hardcoded secrets, pickle…); a *high* finding flags the run |
| Regression | 10 | regression suite pass rate |

Missing metrics (tokens, cost) are shown as **unavailable**. Human review
(verdict, comments, category overrides) is stored separately and never changes
the automatic score. Incomplete/failed executions keep their status and are
distinguishable from evaluator failures (`error` field).

## API

`GET /api/dashboard` · `GET|POST /api/providers`, `PATCH /api/providers/{id}`,
`POST /api/providers/{id}/test` · `GET /api/tasks[/{slug}]` ·
`POST /api/runs` · `POST /api/runs/{id}/rerun` · `POST /api/import` ·
`GET /api/runs[/{id}]` · `GET /api/executions/{id}` ·
`GET /api/executions/{id}/report` (JSON export) ·
`POST /api/executions/{id}/review` · `GET /api/compare?task_slug=…`

## Tests

```bash
python -m pytest tests -q
```

## Limitations (MVP)

- Evaluation runs in a disposable **copy** of the workspace on the host
  (hidden tests injected fresh, candidate code cannot see them during agent
  execution). Docker Compose provides PostgreSQL persistence; running agent
  processes inside containers with CPU/memory cgroup limits is the documented
  next step — the workspace/evaluator split is already in place for it.
- CLI providers depend on whatever the local binary supports; manual import
  covers tools without a stable automation interface.
- Security scanning is pattern-based, not a full SAST suite.
- Token/cost metrics are recorded only when an agent reports them.
