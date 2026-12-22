<div align="center">

# 🏟️ AgentArena — Benchmark AI Coding Agents With Real Tests, Not Vibes

**Compare Claude Code, OpenCode, Antigravity and any CLI coding agent on identical tasks — then score their actual code with hidden pytest suites, lint and security scans. No LLM grading another LLM.**

[![Tests](https://github.com/saahilkhan17/agentarena/actions/workflows/tests.yml/badge.svg)](https://github.com/saahilkhan17/agentarena/actions/workflows/tests.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![18 Benchmark Tasks](https://img.shields.io/badge/Benchmarks-18_tasks-green.svg)](#-benchmark-tasks)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-agentarena--one.vercel.app-brightgreen)](https://agentarena-one.vercel.app)

</div>

> AI coding assistants sound confident even when their code is wrong. AgentArena doesn't take their word for it: every agent gets the same starter code, the same instructions and the same timeout — in an isolated workspace — and the diff it produces is executed against tests it has never seen. The score you get is arithmetic over stored test results, fully reproducible after the fact.

**Keywords:** AI coding agent benchmark · Claude Code vs OpenCode comparison · LLM code evaluation harness · AI coding assistant testing · SWE-bench alternative for local agents · Antigravity benchmark · agent reliability scoring

---

## 📑 Table of Contents

- [Why AgentArena?](#-why-agentarena)
- [Features](#-features)
- [Quick Start](#-quick-start)
- [Try It in 60 Seconds](#-try-it-in-60-seconds)
- [Results Dashboard](#-results-dashboard)
- [How Scoring Works](#-how-scoring-works)
- [Benchmark Tasks](#-benchmark-tasks)
- [Supported Coding Agents](#-supported-coding-agents)
- [Architecture](#-architecture)
- [API Reference](#-api-reference)
- [Configuration](#-configuration)
- [Security Model](#-security-model)
- [Testing](#-testing)
- [Limitations & Roadmap](#-limitations--roadmap)
- [FAQ](#-faq)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🤔 Why AgentArena?

AI generates code fast, but generated code is not automatically correct. Typical failures: wrong business logic, missing edge cases, broken existing behaviour, SQL injection, hardcoded secrets, silent regressions. Asking the same model "is this good?" won't catch any of that.

AgentArena evaluates **output, not explanations**:

| ❌ Trust-the-agent | ✅ AgentArena |
|---|---|
| Agent claims the task is done | Hidden tests decide pass/fail |
| One-off demo prompts | 18 versioned, reproducible tasks |
| Cherry-picked examples | Same starter, timeout & environment for every agent |
| LLM-as-judge scores | Deterministic scoring from stored test results |
| Security discovered later | Automatic security scan flags the run immediately ⚑ |

---

## ✨ Features

- **Provider adapters** — Claude Code, OpenCode, Antigravity (manual import) and any custom CLI agent behind one interface: `check_availability()`, `execute_task()`, `collect_changes()`, `cleanup()`
- **Isolated workspaces** — every agent edits its own copy of the starter repo; patches are collected as git diffs; evaluation runs in a *fresh copy* with hidden tests injected, so candidates can't tamper with the test suite
- **Automated evaluation engine** — hidden pytest suites, acceptance tests, regression tests, py_compile + Ruff quality checks, duplication analysis, and deterministic security pattern scanning (f-string SQL, `eval`/`exec`, `shell=True`, hardcoded secrets, unsafe pickle…)
- **Transparent scoring ( /100)** — functional 40 · compliance 20 · quality 15 · security 15 · regression 10, recalculable from stored results; a high-severity security finding prominently **flags** the run
- **Head-to-head comparison** — stacked score breakdown, test pass rates, findings, duration and token usage (when the agent reports it; otherwise honestly labelled *unavailable*)
- **Manual result import** — paste a git patch or full file from tools without an automation interface; evaluated *exactly* like an automated run
- **Human review** — inspect diffs, failed tests and findings; add verdicts/comments/category overrides, always stored separately from the automatic score
- **History & reports** — every execution preserved; re-run benchmarks, export a full JSON report per execution
- **Results dashboard** — self-contained page at `/results` (alias `/dashboard`) with agent leaderboard bars, inline SVG recent-scores chart, stat cards, tasks and executions tables, light/dark mode toggle, responsive layout, and zero CDN or external dependencies
- **18 benchmark tasks** — versioned tasks across authentication, SQL, caching, API design, concurrency, data processing, date/time, search, reliability, error handling, refactoring, unit testing and security
- **Secrets never stored** — providers reference auth by environment-variable *name* only; values are never accepted, stored or displayed

---

## 🚀 Quick Start

### Local (SQLite, no setup)

```bash
git clone https://github.com/saahilkhan17/agentarena.git
cd agentarena
pip install -r requirements.txt
uvicorn app.main:app --port 8010
```

Open **http://localhost:8010** for the main UI — no API key required. Open **http://localhost:8010/results** (alias `/dashboard`) for the results dashboard.

### Docker Compose (PostgreSQL)

```bash
docker compose up --build
# AgentArena → http://localhost:8010   (Postgres on localhost:5433)
```

### One-line test run via the API

```bash
# list providers & tasks
curl http://localhost:8010/api/providers
curl http://localhost:8010/api/tasks

# run the synthetic reference provider on the JWT task
curl -X POST http://localhost:8010/api/runs -H 'Content-Type: application/json' \
  -d '{"task_slug":"jwt-auth-token","provider_ids":[1]}'
```

---

## ⏱️ Try It in 60 Seconds

1. Open **http://localhost:8010** → **Run & import**
2. Task: *Signed auth token with expiry* → check **Reference solution (synthetic)** → **Start run**
   *(synthetic = applies each task's reference solution, clearly labelled in every table; it exists so the full pipeline works with zero external agents installed)*
3. Watch the execution complete, click it: score breakdown, per-test results, git diff, security findings, logs
4. Import a deliberately broken `app.py` via **Import a manual result** and watch it score low — then open **Compare** to see both side by side
5. Open **http://localhost:8010/results** to see the leaderboard, recent-scores chart, tasks and execution history

In the test suite, the reference solution scores **100.0** on the JWT task (7/7 tests), while an f-string-SQL submission is **security-flagged** even before its test failures are counted.

---

## 📊 Results Dashboard

AgentArena includes a self-contained results dashboard at **`GET /results`** (alias **`GET /dashboard`**). It requires no build step, no CDN, and no external assets — so it renders identically offline.

![AgentArena results dashboard](docs/dashboard.png)

*Screenshot of the local `/results` dashboard displaying the measured reference-vs-starter run tabulated below (12 executions, average score 79.3, success rate 66.7%).*

What the page shows:

- **Stat cards** — active benchmark tasks, configured/available providers, total/scored executions, average score, and success rate (score ≥ 60)
- **Agent leaderboard** — CSS bar chart and ranking table with run count, average score, and best score per provider
- **Recent scores chart** — inline SVG bar chart of the latest scored executions (oldest → newest)
- **Recent executions table** — task, provider, status, score, tests passed, duration, and date
- **Benchmark tasks table** — slug, name, category, and difficulty for all registered tasks
- **Light & dark mode** — built-in theme toggle, responsive layout, offline-ready with zero external dependencies
- **Empty state** — before any scored execution exists, placeholder bars appear clearly labelled **`SAMPLE PREVIEW — not real results`** and are never mixed into the stat cards

### Measured sample results

| Task | Reference score | Reference tests | Starter score | Starter tests |
|---|---:|---:|---:|---:|
| `jwt-auth-token` | 100.0 | 7/7 | 82.0 | 6/7 |
| `fix-pagination` | 100.0 | 8/8 | 61.7 | 4/8 |
| `lru-cache-ttl` | 100.0 | 10/10 | 40.0 | 2/10 |
| `rate-limiter` | 100.0 | 9/9 | 58.1 | 4/9 |
| `search-ranking` | 100.0 | 9/9 | 51.4 | 4/9 |
| `upload-validation` | 100.0 | 11/11 | 58.3 | 5/11 |
| **Average** | **100.0** | — | **58.6** | — |

*Method (local run, Dec 2026):* built-in **synthetic** reference-solution provider vs. starter code imported as a baseline, scored by the real evaluator (12 executions total, dashboard average **79.3**, success rate **66.7%**). Starter scores are low because the starter code is intentionally buggy — that gap is the point.

---

## 📐 How Scoring Works

Scores are calculated **only** from measured results — reproducible from the stored `test_results`, `security_findings` and quality details of each execution.

| Category | Weight | Measured from |
|---|---:|---|
| Functional correctness | 40 | Hidden pytest suite pass rate |
| Requirement compliance | 20 | Acceptance tests (`test_accept_*`) pass rate |
| Code quality | 15 | `py_compile`, duplicate-line ratio, Ruff when installed |
| Security | 15 | Deterministic scans; −5 per high, −2 per medium, −1 per low finding |
| Regression | 10 | Regression suite (previously-passing behaviour) pass rate |

Rules that never bend:

- 🚨 A **high-severity security finding flags the run** (`⚑ FLAGGED — mandatory security failure`) regardless of test score.
- ❌ Failed tests are never silently dropped.
- ❔ Missing metrics (tokens, cost) are labelled **unavailable**, never invented.
- 🧑 Human overrides live in `reviewer_feedback`, separate from the automatic score.
- 🔁 Re-running the evaluator on stored artifacts reproduces the same score.

**Verdicts:** `Excellent` ≥ 85 · `Pass` ≥ 60 · `Partial` ≥ 40 · `Fail` < 40 · `FLAGGED` on high security findings.

---

## 🧪 Benchmark Tasks

Every task ships as `benchmarks/<slug>/` with `task.json`, a broken/incomplete `starter/app.py`, a `solution/app.py`, and independent hidden + regression test suites. `scripts/generate_benchmarks.py` generates the original 10 tasks; the 8 newer tasks are maintained directly under `benchmarks/`. Every task's reference solution is verified passing its hidden and regression suites, and every starter fails at least one hidden test (except `refactor-duplicated-pricing`, whose starter passes its functional tests by design since it is a refactoring task).

| # | Task | Category | Difficulty | What it catches |
|---|---|---|---|---|
| 1 | `jwt-auth-token` | Authentication | Medium | Missing expiry checks, tamperable tokens |
| 2 | `fix-pagination` | Bug fixing | Easy | Off-by-one errors, overlapping pages |
| 3 | `crud-sqlite-users` | SQL & databases | Medium | Stubbed update/delete, broken CRUD |
| 4 | `input-validation` | Error handling | Easy | Missing validation, unreported field errors |
| 5 | `fix-sql-top-customers` | SQL & databases | Medium | Wrong joins/aggregation, counting cancelled orders |
| 6 | `pricing-service` | Unit testing | Easy | Discount-before-tax ordering, rounding, negative inputs |
| 7 | `role-based-access` | Authentication | Medium | Over-permissive RBAC matrices |
| 8 | `error-handling-payload` | Error handling | Easy | Exceptions escaping instead of per-item errors |
| 9 | `refactor-duplicated-pricing` | Refactoring | Easy | Behaviour changes during dedupe; duplication (quality score) |
| 10 | `security-search-input` | Security | Medium | SQL injection via f-strings, unescaped LIKE wildcards |
| 11 | `lru-cache-ttl` | Caching | Medium | LRU eviction ordering and TTL expiry |
| 12 | `rate-limiter` | API design | Medium | Per-key fixed-window rate limits |
| 13 | `csv-import-parser` | Data processing | Easy | Quoted fields, blank rows and duplicate headers |
| 14 | `timezone-scheduling` | Date and time | Medium | `zoneinfo` conversion and business days |
| 15 | `thread-safe-counter` | Concurrency | Medium | Locked counter updates with validation |
| 16 | `upload-validation` | Security | Medium | Extension, double-extension, size and content-type checks |
| 17 | `search-ranking` | Search | Medium | Weighted title/body ranking |
| 18 | `retry-backoff` | Reliability | Easy | Exponential backoff with cap |

Categories also covered by design include REST API behaviour, performance-independent quality checks, and documentation-adjacent prompts (via `TASK.md`).

---

## 🤖 Supported Coding Agents

| Agent | Integration | How |
|---|---|---|
| **Claude Code** | CLI adapter | `claude -p {prompt}` — availability probed via `--version` |
| **OpenCode** | CLI adapter | `opencode run {prompt}` in the isolated workspace |
| **Antigravity** | Manual import | Paste patch / full file; evaluated identically |
| **Any CLI agent** | Custom provider | Add a command template — `{prompt}` and `{workspace}` tokens, no shell |
| Reference solution | Built-in *(synthetic)* | Applies `solution/app.py`; for evaluator demos & tests only |

Provider auth: set e.g. `ANTHROPIC_API_KEY` in the server environment and reference it **by name** in the provider config. AgentArena stores only the name and reports whether it's set.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph UI["Browser UI"]
        D[Main UI · Compare · History]
        RD[Results dashboard · /results]
    end
    subgraph API["FastAPI API"]
        R[Runs / Providers / Import / Review]
    end
    subgraph ENG["Execution Engine"]
        W[Isolated workspace<br/>git baseline]
        P[Provider adapters<br/>CLI · Manual · Reference]
        C[Collect diff, logs, usage]
    end
    subgraph EVAL["Evaluation Engine"]
        T[Hidden + acceptance +<br/>regression pytest]
        Q[Compile · Ruff · duplication]
        S[Security pattern scans]
        SC[Deterministic scoring /100]
    end
    DB[(PostgreSQL<br/>or SQLite)]
    D --> R --> ENG
    RD --> R
    P --> W --> C --> EVAL
    EVAL --> DB
    R --> DB
```

```
agentarena/
├── app/
│   ├── main.py        # API + UI routes: providers, tasks, runs, import, compare, review, reports
│   ├── models.py      # 9 SQLAlchemy entities (providers, tasks, runs, executions, artifacts, results…)
│   ├── providers.py   # Adapter interface + CLI/manual/reference implementations
│   ├── execution.py   # Isolated workspaces, git patch collection, background runs
│   ├── evaluator.py   # pytest runner, security scans, quality checks, scoring
│   └── static/        # Main UI (index.html/app.js/style.css) + results.html dashboard (no build step)
├── benchmarks/        # 18 reproducible tasks: starter + solution + hidden tests
├── docs/
│   └── dashboard.png  # Screenshot of /results showing measured sample run
├── scripts/           # Generator for the original 10 benchmarks
├── tests/             # Platform test suite (38 tests)
├── CONTRIBUTING.md    # Contribution guide & benchmark schema
├── pyproject.toml     # Ruff & pytest configuration
├── docker-compose.yml # PostgreSQL + backend
└── requirements.txt
```

Stack: **Python · FastAPI · Pydantic · SQLAlchemy · PostgreSQL/SQLite · pytest · Ruff · git** — frontend is dependency-free vanilla JS served by the API (no Node build needed).

---

## 🔌 API Reference

| Endpoint | Purpose |
|---|---|
| `GET /results` | Self-contained HTML results dashboard (leaderboard, charts, tasks, executions) |
| `GET /dashboard` | Alias for `GET /results` (HTML results dashboard) |
| `GET /api/health` | Service status |
| `GET /api/dashboard` | Totals, success rate, recent failures |
| `GET /api/providers` · `POST /api/providers` | List / add providers (no secret values accepted) |
| `PATCH /api/providers/{id}` · `POST /api/providers/{id}/test` | Enable/disable, configure, probe availability |
| `GET /api/tasks` · `GET /api/tasks/{slug}` | Benchmark library |
| `POST /api/runs` | Execute agents on a task (background, isolated) |
| `POST /api/runs/{id}/rerun` | Re-run a previous benchmark |
| `POST /api/import` | Import manual results (patch and/or files) |
| `GET /api/runs` · `GET /api/runs/{id}` | History |
| `GET /api/executions/{id}` | Full detail: diff, tests, findings, score, feedback |
| `GET /api/executions/{id}/report` | Export JSON report |
| `POST /api/executions/{id}/review` | Human verdict / override (stored separately) |
| `GET /api/compare?task_slug=…` | Measured cross-agent comparison |

---

## ⚙️ Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./agentarena.db` | PostgreSQL via Compose, or SQLite locally |
| `ANTHROPIC_API_KEY` | — | Passed through to CLI providers that name it (never stored) |

See `.env.example`.

---

## 🔒 Security Model

- Each agent works in a **disposable copy** of a synthetic starter repo — never production code, never your home directory.
- Evaluation copies the workspace fresh and **injects hidden tests** the candidate never saw.
- CLI providers run **without a shell** (argv templates); timeouts enforced per task.
- Secrets: env-var *names* only in the database; presence reported as a boolean.
- Every execution event (logs, diff, findings, errors) is persisted for audit.

---

## ✅ Testing

```bash
# Run the test suite (38 tests, all passing)
python -m pytest tests -q

# Run tests with coverage for app/
python -m pytest tests -q --cov=app --cov-report=term-missing

# Lint app/, tests/, and scripts/ (benchmarks/ is excluded via pyproject.toml)
ruff check .
```

Measured coverage of `app/` via `pytest-cov`: **90%** (705 statements, 74 missed — `main.py` 98%, `models.py`/`db.py` 100%, `evaluator.py` 82%, `execution.py` 80%, `providers.py` 65%).

CI (`.github/workflows/tests.yml`) runs `ruff check .` plus `pytest` with coverage on every push and pull request (see the Tests badge above). All 18 benchmark reference solutions pass their hidden and regression suites; starter implementations fail at least one hidden test (except `refactor-duplicated-pricing`, whose starter passes its functional tests by design since it is a refactoring task).

---

## ⚠️ Limitations & Roadmap

**MVP limitations (honest list):**

- Agent processes run on the host inside isolated workspace *copies*; containerised execution with CPU/memory cgroup limits is the documented next step (Compose already provides Postgres persistence, and the workspace/evaluator split is in place for it).
- CLI support depends on each tool's local interface; manual import covers the rest.
- Security scanning is deterministic pattern-based, not full SAST.
- Token/cost metrics appear only when an agent reports them.

**Roadmap:** Docker-sandboxed agent execution · per-provider version tracking · scheduled regression sweeps · GitHub Action that benchmarks a PR's agent changes.

---

## ❓ FAQ

**Is this an LLM judging other LLMs?**
No. Scores come from pytest, compile/Ruff checks and deterministic security patterns. There is no model in the scoring path.

**Which agents can I benchmark?**
Any agent with a local CLI (Claude Code, OpenCode, custom scripts) via command templates, plus any tool at all via manual patch/file import.

**Do I need API keys to try it?**
No — the synthetic reference provider exercises the whole pipeline. Keys are only needed for real CLI agents, and only ever referenced by env-var name.

**Can agents cheat by reading the tests?**
Hidden tests are injected only into the evaluation copy, after the agent finishes. The workspace the agent sees contains just the starter code and `TASK.md`.

**How is this different from SWE-bench?**
SWE-bench evaluates models on curated GitHub issues. AgentArena is a self-hostable harness for comparing *your* agent workflows on *your* tasks — including tools with no benchmark presence at all — with security, quality and regression dimensions included.

---

## 🤝 Contributing

Issues and PRs welcome — see **[CONTRIBUTING.md](CONTRIBUTING.md)** for local setup, the `task.json` schema, Ruff configuration and PR expectations, and use the templates in `.github/ISSUE_TEMPLATE/` for bug reports and feature requests.

Quick summary for adding a benchmark task:

1. Create `benchmarks/<slug>/` directly (the library is at 18 tasks; `scripts/generate_benchmarks.py` generates only the original 10) with `task.json`, `starter/app.py`, `solution/app.py`, `tests/test_hidden.py` (name requirement tests `test_accept_*`) and `tests/test_regression.py`.
2. Verify: reference passes all hidden + regression tests, starter fails at least one hidden test (unless it is a refactoring task).
3. Run `ruff check .` and `python -m pytest tests -q --cov=app --cov-report=term-missing`, then open a PR.

---

## 📄 License

MIT — see [LICENSE](LICENSE).

---

<div align="center">

**AgentArena** · Evaluate AI coding agents by what their code *does*, not by what they *say* it does.

Claude Code benchmark · OpenCode benchmark · Antigravity evaluation · AI agent comparison · LLM code quality scoring · coding assistant reliability testing

</div>
