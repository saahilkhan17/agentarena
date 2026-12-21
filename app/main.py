"""AgentArena API: providers, benchmark tasks, runs, evaluation, comparison, review."""
import json
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import execution as execution_engine
from . import models, providers
from .db import SessionLocal, get_db, init_db

ROOT = Path(__file__).resolve().parents[1]
BENCH_DIR = ROOT / "benchmarks"
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="AgentArena", version="1.0.0")


# ----------------------------- schemas -----------------------------
class ProviderIn(BaseModel):
    name: str
    kind: str = "cli"
    command_template: str = ""
    binary: str = ""
    auth_env_var: str = ""  # NAME of an env var only; secret values are never accepted/stored
    enabled: bool = True


class ProviderPatch(BaseModel):
    enabled: bool | None = None
    command_template: str | None = None
    binary: str | None = None
    auth_env_var: str | None = None


class RunIn(BaseModel):
    task_slug: str
    provider_ids: list[int] = Field(min_length=1)


class ImportIn(BaseModel):
    task_slug: str
    provider_id: int | None = None
    provider_name: str = "Antigravity (manual import)"
    patch_text: str | None = None
    files: dict[str, str] | None = None
    logs: str = ""
    usage: dict | None = None


class ReviewIn(BaseModel):
    reviewer: str = ""
    verdict: str = ""  # accepted | rejected
    comment: str = ""
    override_category: str = ""
    override_score: float | None = None
    explanation: str = ""


# ----------------------------- seeding -----------------------------
def seed(db: Session):
    existing_slugs = {row[0] for row in db.query(models.BenchmarkTask.slug).all()}
    for task_json in sorted(BENCH_DIR.glob("*/task.json")):
        data = json.loads(task_json.read_text(encoding="utf-8"))
        if data["id"] not in existing_slugs:
            db.add(models.BenchmarkTask(
                slug=data["id"], name=data["name"], category=data["category"],
                difficulty=data["difficulty"], description=data["description"],
                requirements=data["requirements"], acceptance_criteria=data["acceptance_criteria"],
                max_execution_seconds=data["max_execution_seconds"], path=str(task_json.parent)))
            existing_slugs.add(data["id"])
    defaults = [
        models.Provider(name="Reference solution (synthetic)", kind="reference",
                        command_template="", binary="", auth_env_var=""),
        models.Provider(name="Antigravity (manual import)", kind="manual",
                        command_template="", binary="", auth_env_var=""),
        models.Provider(name="OpenCode", kind="cli", binary="opencode",
                        command_template="opencode run {prompt}", auth_env_var=""),
        models.Provider(name="Claude Code", kind="cli", binary="claude",
                        command_template="claude -p {prompt}", auth_env_var="ANTHROPIC_API_KEY"),
    ]
    existing = {p.name for p in db.query(models.Provider).all()}
    for p in defaults:
        if p.name not in existing:
            db.add(p)
    db.commit()


@app.on_event("startup")
def startup():
    init_db()
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()


# ----------------------------- serializers -----------------------------
def provider_out(p: models.Provider):
    avail = providers.check_availability(p)
    return {"id": p.id, "name": p.name, "kind": p.kind, "command_template": p.command_template,
            "binary": p.binary, "auth_env_var": p.auth_env_var, "auth_env_present": avail["auth_env_present"],
            "enabled": p.enabled, "available": avail["available"], "version": avail["version"] or p.version,
            "detail": avail["detail"], "executions": len(p.executions),
            "created_at": p.created_at.isoformat() if p.created_at else None}


def task_out(t: models.BenchmarkTask):
    return {"id": t.id, "slug": t.slug, "name": t.name, "category": t.category,
            "difficulty": t.difficulty, "description": t.description,
            "requirements": t.requirements or [], "acceptance_criteria": t.acceptance_criteria or [],
            "max_execution_seconds": t.max_execution_seconds}


def eval_out(ev):
    if not ev:
        return None
    return {"total": ev.total_score, "functional": ev.functional_score, "compliance": ev.compliance_score,
            "quality": ev.quality_score, "security": ev.security_score, "regression": ev.regression_score,
            "verdict": ev.verdict, "security_flagged": ev.security_flagged, "details": ev.details}


def execution_summary(ex: models.AgentExecution, db: Session):
    ev = ex.evaluation
    tests = ex.test_results or []
    return {"id": ex.id, "run_id": ex.run_id, "task_slug": ex.task.slug if ex.task else None,
            "task_name": ex.task.name if ex.task else None,
            "provider": ex.provider.name if ex.provider else None, "provider_id": ex.provider_id,
            "kind": ex.provider.kind if ex.provider else None,
            "status": ex.status, "duration_seconds": round(ex.duration_seconds or 0, 2),
            "changed_files": ex.changed_files or [], "usage": ex.usage or {},
            "error": ex.error or "", "created_at": ex.created_at.isoformat() if ex.created_at else None,
            "score": ev.total_score if ev else None, "verdict": ev.verdict if ev else None,
            "security_flagged": bool(ev.security_flagged) if ev else False,
            "tests_passed": sum(1 for t in tests if t.status == "passed"),
            "tests_total": len(tests),
            "findings": len(ex.security_findings or [])}


def execution_detail(ex: models.AgentExecution, db: Session):
    out = execution_summary(ex, db)
    out.update({
        "logs": ex.logs or "", "git_diff": ex.git_diff or "",
        "tests": [{"suite": t.suite, "name": t.name, "status": t.status, "message": t.message} for t in ex.test_results],
        "findings": [{"severity": f.severity, "rule": f.rule, "file": f.file, "line": f.line, "message": f.message}
                     for f in ex.security_findings],
        "evaluation": eval_out(ex.evaluation),
        "artifacts": [{"kind": a.kind, "path": a.path, "chars": len(a.content or "")} for a in ex.artifacts],
        "feedback": [{"reviewer": f.reviewer, "verdict": f.verdict, "comment": f.comment,
                      "override_category": f.override_category, "override_score": f.override_score,
                      "explanation": f.explanation,
                      "created_at": f.created_at.isoformat() if f.created_at else None} for f in ex.feedback],
    })
    return out


# ----------------------------- API -----------------------------
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "AgentArena", "version": "1.0.0"}


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    execs = db.query(models.AgentExecution).all()
    done = [e for e in execs if e.evaluation]
    scores = [e.evaluation.total_score for e in done]
    failed = [e for e in execs if e.status in ("failed", "timeout")]
    return {
        "total_evaluations": len(done),
        "total_executions": len(execs),
        "available_agents": sum(1 for p in db.query(models.Provider).all()
                                if p.enabled and providers.check_availability(p)["available"]),
        "completed_runs": db.query(models.BenchmarkRun).filter(models.BenchmarkRun.status.like("completed%")).count(),
        "average_score": round(sum(scores) / len(scores), 1) if scores else None,
        "success_rate": round(100 * sum(1 for e in done if e.evaluation.total_score >= 60) / len(done), 1) if done else None,
        "tasks": db.query(models.BenchmarkTask).count(),
        "recent_failures": [execution_summary(e, db) for e in failed[-5:][::-1]],
        "recent": [execution_summary(e, db) for e in sorted(execs, key=lambda x: x.id)[-8:][::-1]],
    }


@app.get("/api/providers")
def list_providers(db: Session = Depends(get_db)):
    return [provider_out(p) for p in db.query(models.Provider).order_by(models.Provider.id).all()]


@app.post("/api/providers", status_code=201)
def create_provider(body: ProviderIn, db: Session = Depends(get_db)):
    if db.query(models.Provider).filter_by(name=body.name).first():
        raise HTTPException(409, "provider with that name already exists")
    p = models.Provider(**body.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return provider_out(p)


@app.patch("/api/providers/{provider_id}")
def patch_provider(provider_id: int, body: ProviderPatch, db: Session = Depends(get_db)):
    p = db.get(models.Provider, provider_id)
    if not p:
        raise HTTPException(404, "provider not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return provider_out(p)


@app.post("/api/providers/{provider_id}/test")
def test_provider(provider_id: int, db: Session = Depends(get_db)):
    p = db.get(models.Provider, provider_id)
    if not p:
        raise HTTPException(404, "provider not found")
    avail = providers.check_availability(p)
    if avail["version"]:
        p.version = avail["version"]
        db.commit()
    return {"provider_id": p.id, **avail}


@app.get("/api/tasks")
def list_tasks(db: Session = Depends(get_db)):
    return [task_out(t) for t in db.query(models.BenchmarkTask).order_by(models.BenchmarkTask.category, models.BenchmarkTask.id).all()]


@app.get("/api/tasks/{slug}")
def get_task(slug: str, db: Session = Depends(get_db)):
    t = db.query(models.BenchmarkTask).filter_by(slug=slug).first()
    if not t:
        raise HTTPException(404, "task not found")
    return task_out(t)


def _get_task(db, slug):
    t = db.query(models.BenchmarkTask).filter_by(slug=slug).first()
    if not t:
        raise HTTPException(404, f"benchmark task '{slug}' not found")
    return t


@app.post("/api/runs", status_code=201)
def create_run(body: RunIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    task = _get_task(db, body.task_slug)
    run = models.BenchmarkRun(task_id=task.id, status="running")
    db.add(run)
    db.flush()
    execution_ids = []
    for pid in body.provider_ids:
        p = db.get(models.Provider, pid)
        if not p:
            raise HTTPException(404, f"provider {pid} not found")
        if not p.enabled:
            raise HTTPException(400, f"provider '{p.name}' is disabled")
        ex = models.AgentExecution(run_id=run.id, provider_id=p.id, task_id=task.id, status="queued")
        db.add(ex)
        db.flush()
        execution_ids.append(ex.id)
    db.commit()
    for eid in execution_ids:
        background.add_task(execution_engine.run_execution, eid)
    return {"run_id": run.id, "task_slug": task.slug, "execution_ids": execution_ids, "status": "running"}


@app.post("/api/import", status_code=201)
def import_result(body: ImportIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    """Manual artifact import (e.g. Antigravity): patch text and/or full files."""
    if not body.patch_text and not body.files:
        raise HTTPException(400, "provide patch_text and/or files")
    task = _get_task(db, body.task_slug)
    provider = None
    if body.provider_id:
        provider = db.get(models.Provider, body.provider_id)
    if provider is None:
        provider = db.query(models.Provider).filter_by(name=body.provider_name).first()
    if provider is None:
        provider = models.Provider(name=body.provider_name, kind="manual")
        db.add(provider)
        db.flush()
    run = models.BenchmarkRun(task_id=task.id, status="running")
    db.add(run)
    db.flush()
    ex = models.AgentExecution(run_id=run.id, provider_id=provider.id, task_id=task.id,
                                status="queued", usage=body.usage or {})
    db.add(ex)
    db.flush()
    db.commit()
    background.add_task(execution_engine.run_execution, ex.id, body.patch_text, body.files,
                        f"[manual import] supplied by {provider.name}\n{body.logs}\n")
    return {"run_id": run.id, "execution_id": ex.id, "status": "queued"}


@app.get("/api/runs")
def list_runs(db: Session = Depends(get_db)):
    runs = db.query(models.BenchmarkRun).order_by(models.BenchmarkRun.id.desc()).limit(50).all()
    return [{"id": r.id, "task_slug": r.task.slug, "task_name": r.task.name, "status": r.status,
             "created_at": r.created_at.isoformat() if r.created_at else None,
             "executions": [execution_summary(e, db) for e in r.executions]} for r in runs]


@app.get("/api/runs/{run_id}")
def get_run(run_id: int, db: Session = Depends(get_db)):
    r = db.get(models.BenchmarkRun, run_id)
    if not r:
        raise HTTPException(404, "run not found")
    return {"id": r.id, "task_slug": r.task.slug, "task_name": r.task.name, "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "executions": [execution_summary(e, db) for e in r.executions]}


@app.post("/api/runs/{run_id}/rerun", status_code=201)
def rerun(run_id: int, background: BackgroundTasks, db: Session = Depends(get_db)):
    old = db.get(models.BenchmarkRun, run_id)
    if not old:
        raise HTTPException(404, "run not found")
    run = models.BenchmarkRun(task_id=old.task_id, status="running")
    db.add(run)
    db.flush()
    ids = []
    for e in old.executions:
        # rerunning a manual import without its original artifact would be meaningless
        if e.provider and e.provider.kind == "manual":
            continue
        ex = models.AgentExecution(run_id=run.id, provider_id=e.provider_id, task_id=old.task_id, status="queued")
        db.add(ex)
        db.flush()
        ids.append(ex.id)
    db.commit()
    for eid in ids:
        background.add_task(execution_engine.run_execution, eid)
    return {"run_id": run.id, "execution_ids": ids}


@app.get("/api/executions/{execution_id}")
def get_execution(execution_id: int, db: Session = Depends(get_db)):
    ex = db.get(models.AgentExecution, execution_id)
    if not ex:
        raise HTTPException(404, "execution not found")
    return execution_detail(ex, db)


@app.post("/api/executions/{execution_id}/review", status_code=201)
def add_review(execution_id: int, body: ReviewIn, db: Session = Depends(get_db)):
    ex = db.get(models.AgentExecution, execution_id)
    if not ex:
        raise HTTPException(404, "execution not found")
    fb = models.ReviewerFeedback(execution_id=ex.id, **body.model_dump())
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "execution_id": ex.id, "verdict": fb.verdict,
            "note": "human override stored separately from the automatic score"}


@app.get("/api/compare")
def compare(task_slug: str, db: Session = Depends(get_db)):
    task = _get_task(db, task_slug)
    execs = (db.query(models.AgentExecution).filter_by(task_id=task.id)
             .filter(models.AgentExecution.evaluation.has()).all())
    rows = []
    for ex in execs:
        ev = ex.evaluation
        tests = ex.test_results or []
        rows.append({
            "execution_id": ex.id, "provider": ex.provider.name, "kind": ex.provider.kind,
            "status": ex.status, "score": ev.total_score, "verdict": ev.verdict,
            "flagged": ev.security_flagged,
            "breakdown": {"functional": ev.functional_score, "compliance": ev.compliance_score,
                          "quality": ev.quality_score, "security": ev.security_score,
                          "regression": ev.regression_score},
            "tests_passed": sum(1 for t in tests if t.status == "passed"), "tests_total": len(tests),
            "failed_tests": [t.name for t in tests if t.status in ("failed", "error")],
            "findings": len(ex.security_findings or []),
            "duration_seconds": round(ex.duration_seconds or 0, 2),
            "usage": ex.usage or {},
            "created_at": ex.created_at.isoformat() if ex.created_at else None,
        })
    rows.sort(key=lambda r: r["score"], reverse=True)
    return {"task_slug": task.slug, "task_name": task.name, "rows": rows}


@app.get("/api/executions/{execution_id}/report")
def export_report(execution_id: int, db: Session = Depends(get_db)):
    ex = db.get(models.AgentExecution, execution_id)
    if not ex:
        raise HTTPException(404, "execution not found")
    report = execution_detail(ex, db)
    return JSONResponse(content=report,
                        headers={"Content-Disposition": f"attachment; filename=agentarena-execution-{ex.id}.json"})


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/results")
@app.get("/dashboard")
def results_dashboard():
    return FileResponse(STATIC_DIR / "results.html", media_type="text/html")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
