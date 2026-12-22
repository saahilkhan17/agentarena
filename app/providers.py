"""Provider adapters: common interface, provider logic kept separate from evaluation.

Kinds:
- reference: synthetic provider that applies the benchmark's reference solution.
  Clearly labelled; exists so the evaluator can be exercised end-to-end without
  any external agent installed. Never presented as a real coding agent.
- manual: results produced elsewhere (e.g. Antigravity) imported as patch/files.
- cli: a locally installed agent invoked from a command template.
  Template tokens: {prompt} (whole task text, single argv), {workspace}.
  No shell is used; the template is split with shlex.
Secrets are never stored: a provider may name an environment variable
(auth_env_var) that must already exist in the server environment. Only its
presence (boolean) is ever reported, never its value.
"""
import os
import shlex
import shutil
import subprocess
import time

PROMPT_TEMPLATE = """You are working in an isolated copy of a small Python project.
File to change: app.py

# Task: {name}
{description}

## Requirements
{requirements}

## Acceptance criteria
{acceptance}

Rules: only edit files in this workspace. Keep the public function signatures unchanged.
"""


def build_prompt(task) -> str:
    reqs = "\n".join(f"- {r}" for r in (task.requirements or []))
    acc = "\n".join(f"- {a}" for a in (task.acceptance_criteria or []))
    return PROMPT_TEMPLATE.format(name=task.name, description=task.description,
                                  requirements=reqs, acceptance=acc)


def check_availability(provider) -> dict:
    env_present = bool(os.environ.get(provider.auth_env_var)) if provider.auth_env_var else True
    if provider.kind == "reference":
        return {"available": True, "version": "synthetic-1.0", "detail": "Built-in reference solution (not a real agent)", "auth_env_present": env_present}
    if provider.kind == "manual":
        return {"available": True, "version": "manual-import", "detail": "Patch/file import; no local binary required", "auth_env_present": env_present}
    binary = provider.binary or (shlex.split(provider.command_template)[0] if provider.command_template.strip() else "")
    path = shutil.which(binary) if binary else None
    version = ""
    if path:
        try:
            out = subprocess.run([path, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
            version = (out.stdout or out.stderr).strip().splitlines()[0][:120] if (out.stdout or out.stderr) else ""
        except Exception:
            version = ""
    return {"available": bool(path), "version": version,
            "detail": f"binary '{binary}' found at {path}" if path else f"binary '{binary}' not found on PATH",
            "auth_env_present": env_present}


def execute(provider, workspace, task, timeout: int) -> dict:
    """Run one provider inside the prepared workspace. Returns status/logs/usage."""
    prompt = build_prompt(task)
    (workspace / "TASK.md").write_text(prompt, encoding="utf-8")
    start = time.time()
    if provider.kind == "reference":
        src = task._dir / "solution" / "app.py"
        shutil.copyfile(src, workspace / "app.py")
        return {"status": "completed", "logs": f"[reference] applied {src}\n", "duration": time.time() - start,
                "usage": {"tokens": None, "cost_usd": None, "source": "unavailable (synthetic provider)"}}
    if provider.kind == "manual":
        return {"status": "imported", "logs": "[manual] imported artifact applied before execution\n",
                "duration": time.time() - start, "usage": {"tokens": None, "cost_usd": None, "source": "unavailable (manual import)"}}
    # cli
    avail = check_availability(provider)
    if not avail["available"]:
        return {"status": "failed", "logs": f"[cli] provider unavailable: {avail['detail']}\n",
                "duration": time.time() - start, "usage": {}, "error": avail["detail"]}
    argv = []
    for tok in shlex.split(provider.command_template):
        argv.append(prompt if tok == "{prompt}" else str(workspace) if tok == "{workspace}" else tok)
    # Windows: bare names don't resolve to npm .cmd/.bat shims via CreateProcess.
    if argv:
        resolved = shutil.which(argv[0]) or argv[0]
        if resolved.lower().endswith((".cmd", ".bat")):
            argv = [os.environ.get("COMSPEC", "cmd.exe"), "/c", resolved, *argv[1:]]
        else:
            argv = [resolved, *argv[1:]]
    try:
        proc = subprocess.run(argv, cwd=str(workspace), capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, env={**os.environ})
        logs = (proc.stdout or "") + (proc.stderr or "")
        status = "completed" if proc.returncode == 0 else "failed"
        return {"status": status, "logs": logs[-20000:], "duration": time.time() - start,
                "usage": {"tokens": None, "cost_usd": None, "source": "unavailable (agent did not report usage)"},
                "error": "" if proc.returncode == 0 else f"agent exited with code {proc.returncode}"}
    except subprocess.TimeoutExpired as e:
        out = ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")) \
            + ((e.stderr or b"").decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or ""))
        return {"status": "timeout", "logs": out[-20000:] + f"\n[cli] timed out after {timeout}s\n",
                "duration": time.time() - start, "usage": {}, "error": f"timed out after {timeout}s"}
    except Exception as e:  # provider failure must not crash the evaluator
        return {"status": "failed", "logs": f"[cli] {type(e).__name__}: {e}\n", "duration": time.time() - start,
                "usage": {}, "error": str(e)}
