"""Execution engine: isolated workspace per agent, git-based patch collection,
then evaluation in a fresh copy with hidden tests injected."""
import shutil
import subprocess
import time
from pathlib import Path

from . import evaluator, models, providers
from .db import SessionLocal

ROOT = Path(__file__).resolve().parents[1]
WORKSPACES = ROOT / "data" / "workspaces"


def _git(cwd, *args):
    try:
        p = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=30)
        return p.stdout or "", p.returncode
    except Exception:
        return "", 1


def _fresh_dir(name: str) -> Path:
    """Return a new empty dir; on Windows a stale dir may survive rmtree (locked files)."""
    import time as _t
    for suffix in ("", f"-{int(_t.time() * 1000)}", f"-{int(_t.time() * 1000)}-2"):
        ws = WORKSPACES / f"{name}{suffix}"
        if ws.exists():
            shutil.rmtree(ws, ignore_errors=True)
        if not ws.exists():
            ws.mkdir(parents=True, exist_ok=True)
            return ws
    raise FileExistsError(f"could not create a fresh workspace dir for {name}")


def prepare_workspace(execution_id: int, task) -> Path:
    ws = _fresh_dir(f"exec-{execution_id}")
    shutil.copyfile(task._dir / "starter" / "app.py", ws / "app.py")
    (ws / "TASK.md").write_text(task.description, encoding="utf-8")
    _git(ws, "init", "-q")
    _git(ws, "config", "user.email", "agentarena@local")
    _git(ws, "config", "user.name", "AgentArena")
    _git(ws, "add", "-A")
    _git(ws, "commit", "-q", "-m", f"baseline {task.slug}")
    return ws


def safe_join(ws: Path, rel: str) -> Path:
    p = (ws / rel).resolve()
    if not str(p).startswith(str(ws.resolve())):
        raise ValueError(f"path escapes workspace: {rel}")
    return p


def apply_import(ws: Path, patch_text: str | None, files: dict | None) -> str:
    log = ""
    if files:
        for rel, content in files.items():
            dest = safe_join(ws, rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")
            log += f"[import] wrote {rel} ({len(content)} chars)\n"
    if patch_text:
        pf = ws / "_import.patch"
        pf.write_text(patch_text, encoding="utf-8")
        out, rc = _git(ws, "apply", str(pf))
        if rc != 0:
            out2, rc2 = _git(ws, "apply", "--reject", str(pf))
            log += f"[import] git apply rc={rc} {out} retry rc={rc2} {out2}\n"
            if rc2 != 0:
                raise ValueError(f"patch did not apply cleanly: {(out + out2)[-500:]}")
        else:
            log += "[import] patch applied with git apply\n"
        pf.unlink(missing_ok=True)
    return log


def collect_changes(ws: Path):
    _git(ws, "add", "-A")
    diff, _ = _git(ws, "diff", "--cached")
    status, _ = _git(ws, "status", "--porcelain")
    changed = [line[3:].strip() for line in status.splitlines() if len(line) > 3]
    return diff, changed


def run_execution(execution_id: int, patch_text=None, files=None, import_log=""):
    db = SessionLocal()
    try:
        ex = db.get(models.AgentExecution, execution_id)
        task = db.get(models.BenchmarkTask, ex.task_id)
        task._dir = Path(task.path)
        provider = db.get(models.Provider, ex.provider_id)
        ws = prepare_workspace(execution_id, task)
        ex.workspace = str(ws)
        ex.status = "running"
        db.commit()
        logs = ""
        result = {"status": "completed", "logs": "", "duration": 0.0, "usage": {}, "error": ""}
        try:
            if patch_text or files:
                logs += apply_import(ws, patch_text, files)
            result = providers.execute(provider, ws, task, timeout=task.max_execution_seconds)
        except ValueError as e:
            result = {"status": "failed", "logs": logs, "duration": 0, "usage": {}, "error": str(e)}
        logs += result.get("logs", "") + import_log
        ex.logs = logs[-30000:]
        ex.duration_seconds = float(result.get("duration", 0.0))
        ex.usage = result.get("usage", {}) or {}
        ex.error = result.get("error", "")
        status = result.get("status", "completed")
        if patch_text or files:
            status = "imported" if status in ("imported", "completed") else status
        ex.status = status

        diff, changed = collect_changes(ws)
        ex.git_diff = diff
        ex.changed_files = changed
        db.add(models.CodeArtifact(execution_id=ex.id, kind="patch", content=patch_text or "", path="import.patch" if patch_text else ""))
        if files:
            for rel, content in files.items():
                db.add(models.CodeArtifact(execution_id=ex.id, kind="files", path=rel, content=content))
        db.add(models.CodeArtifact(execution_id=ex.id, kind="diff", content=diff, path="git.diff"))
        db.commit()

        # Evaluate in a fresh copy so the agent cannot tamper with hidden tests.
        eval_dir = _fresh_dir(f"eval-{execution_id}")
        eval_dir.rmdir()
        shutil.copytree(ws, eval_dir)
        shutil.rmtree(eval_dir / ".git", ignore_errors=True)
        for junk in ("TASK.md", "_import.patch"):
            (eval_dir / junk).unlink(missing_ok=True)
        ev = evaluator.evaluate(eval_dir, task._dir, eval_timeout=min(300, task.max_execution_seconds + 60))
        for t in ev.pop("tests"):
            db.add(models.TestResult(execution_id=ex.id, **t))
        for f in ev.pop("findings"):
            db.add(models.SecurityFinding(execution_id=ex.id, **f))
        db.add(models.EvaluationResult(execution_id=ex.id, **ev))
        _update_run_status(db, ex.run_id)
        db.commit()
    except Exception as e:  # evaluator failure must be distinguishable from agent failure
        db.rollback()
        ex = db.get(models.AgentExecution, execution_id)
        if ex:
            ex.status = "failed"
            ex.error = f"evaluator error: {type(e).__name__}: {e}"
            ex.logs = (ex.logs or "") + f"\n[evaluator] {ex.error}\n"
            db.commit()
    finally:
        db.close()


def _update_run_status(db, run_id):
    run = db.get(models.BenchmarkRun, run_id)
    if not run:
        return
    statuses = {e.status for e in run.executions}
    if statuses and statuses <= {"completed", "failed", "timeout", "imported"}:
        run.status = "completed" if "failed" not in statuses and "timeout" not in statuses else "completed_with_failures"
    else:
        run.status = "running"
