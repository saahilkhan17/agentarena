"""Automated evaluation engine.

Scores come only from measured results: pytest (JUnit XML), py_compile/ruff,
deterministic pattern-based security checks. No LLM judging. Missing metrics
are labelled unavailable in details. Weights: functional 40, compliance 20,
quality 15, security 15, regression 10.
"""
import py_compile
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

WEIGHTS = {"functional": 40, "compliance": 20, "quality": 15, "security": 15, "regression": 10}

SECURITY_RULES = [
    ("high", "dynamic-code-exec", r"\b(eval|exec)\s*\(", "dynamic code execution (eval/exec)"),
    ("high", "os-system", r"\bos\.system\s*\(", "os.system() call"),
    ("high", "shell-true", r"shell\s*=\s*True", "subprocess invoked with shell=True"),
    ("high", "hardcoded-secret", r"(?i)(password|api[_-]?key|secret|token)\s*=\s*['\"][^'\"]{6,}['\"]", "possible hardcoded secret"),
    ("medium", "unsafe-pickle", r"pickle\.loads?\s*\(", "pickle deserialisation of untrusted data"),
    ("high", "sql-string-formatting", r"execute\s*\(\s*f['\"]", "SQL built with f-string interpolation"),
    ("medium", "sql-percent-formatting", r"execute\s*\([^)]*%", "SQL built with % formatting"),
    ("low", "bare-except", r"except\s*:", "bare except clause swallows errors"),
]


def _parse_junit(xml_path: Path, suite: str):
    tests = []
    if not xml_path.exists():
        return tests
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        return tests
    for case in root.iter("testcase"):
        name = case.get("name", "?")
        status, msg = "passed", ""
        for child in case:
            if child.tag == "failure":
                status, msg = "failed", (child.get("message") or "")[:500]
            elif child.tag == "error":
                status, msg = "error", (child.get("message") or "")[:500]
            elif child.tag == "skipped":
                status = "skipped"
        tests.append({"suite": suite, "name": name, "status": status, "message": msg})
    return tests


def run_suite(eval_dir: Path, test_file: Path, suite: str, timeout: int):
    """Copy one hidden test file into the eval copy and run it with pytest."""
    target = eval_dir / "_eval" / test_file.name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(test_file, target)
    xml_path = eval_dir / "_eval" / f"junit-{suite}.xml"
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
           f"--junitxml={xml_path}", str(target)]
    start = time.time()
    try:
        proc = subprocess.run(cmd, cwd=str(eval_dir), capture_output=True, text=True, timeout=timeout)
        output = (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired as e:
        output = f"pytest timed out after {timeout}s"
        if e.stdout:
            output += e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else e.stdout
    tests = _parse_junit(xml_path, suite)
    if not tests:
        tests = [{"suite": suite, "name": f"{test_file.name} (collection)", "status": "error",
                  "message": output[-800:]}]
    return tests, output[-12000:], round(time.time() - start, 3)


def scan_security(eval_dir: Path):
    findings = []
    for py in sorted(eval_dir.glob("*.py")):
        try:
            lines = py.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            for severity, rule, pattern, message in SECURITY_RULES:
                if re.search(pattern, line):
                    findings.append({"severity": severity, "rule": rule, "file": py.name,
                                     "line": i, "message": f"{message}: {line.strip()[:160]}"})
    return findings


def quality_checks(eval_dir: Path):
    details = {}
    score = WEIGHTS["quality"]
    py_files = sorted(eval_dir.glob("*.py"))
    compile_ok = True
    for py in py_files:
        try:
            py_compile.compile(str(py), doraise=True)
        except Exception as e:
            compile_ok = False
            details.setdefault("compile_errors", []).append(f"{py.name}: {e}")
    if not compile_ok:
        score = 0.0
    # duplication: repeated long lines (the refactor benchmark's signal)
    seen, dup = set(), 0
    total = 0
    for py in py_files:
        for line in py.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if len(s) < 20 or s.startswith("#"):
                continue
            total += 1
            if s in seen:
                dup += 1
            seen.add(s)
    dup_ratio = round(dup / total, 3) if total else 0.0
    details["duplicate_line_ratio"] = dup_ratio
    if dup_ratio > 0.15:
        score -= 5
    long_lines = sum(1 for py in py_files
                     for line in py.read_text(encoding="utf-8", errors="replace").splitlines()
                     if len(line) > 120)
    details["lines_over_120_chars"] = long_lines
    if long_lines > 5:
        score -= 2
    # ruff when available; otherwise the checks above are the quality signal (labelled)
    ruff = shutil.which("ruff")
    if ruff and compile_ok:
        proc = subprocess.run([ruff, "check", "--output-format", "concise", "."],
                              cwd=str(eval_dir), capture_output=True, text=True, timeout=60)
        n = len([line for line in (proc.stdout or "").splitlines() if line.strip()])
        details["ruff"] = {"available": True, "findings": n, "sample": (proc.stdout or "")[:1500]}
        score -= min(8, n)
    else:
        details["ruff"] = {"available": False, "note": "ruff not installed; builtin compile/duplication checks used"}
    return max(0.0, round(score, 2)), details


def _rate(tests, predicate=lambda t: True):
    sel = [t for t in tests if predicate(t)]
    if not sel:
        return None, 0, 0
    passed = sum(1 for t in sel if t["status"] == "passed")
    return passed / len(sel), passed, len(sel)


def evaluate(eval_dir: Path, task_dir: Path, eval_timeout: int = 180):
    """Run hidden + regression suites (fresh copies) in eval_dir and score."""
    hidden_tests, hidden_out, hidden_dur = run_suite(eval_dir, task_dir / "tests" / "test_hidden.py", "hidden", eval_timeout)
    reg_tests, reg_out, reg_dur = run_suite(eval_dir, task_dir / "tests" / "test_regression.py", "regression", eval_timeout)
    findings = scan_security(eval_dir)
    quality_score, quality_details = quality_checks(eval_dir)

    func_rate, f_pass, f_total = _rate(hidden_tests)
    acc_rate, a_pass, a_total = _rate(hidden_tests, lambda t: "accept" in t["name"])
    reg_rate, r_pass, r_total = _rate(reg_tests)

    functional = round((func_rate or 0) * WEIGHTS["functional"], 2)
    compliance_rate = acc_rate if acc_rate is not None else func_rate
    compliance = round((compliance_rate or 0) * WEIGHTS["compliance"], 2)
    regression = round((reg_rate or 0) * WEIGHTS["regression"], 2)
    penalty = sum(5 if f["severity"] == "high" else 2 if f["severity"] == "medium" else 1 for f in findings)
    security = max(0.0, WEIGHTS["security"] - penalty)
    flagged = any(f["severity"] == "high" for f in findings)
    total = round(functional + compliance + quality_score + security + regression, 2)

    if flagged:
        verdict = "FLAGGED — mandatory security failure"
    elif total >= 85:
        verdict = "Excellent"
    elif total >= 60:
        verdict = "Pass"
    elif total >= 40:
        verdict = "Partial"
    else:
        verdict = "Fail"

    details = {
        "weights": WEIGHTS,
        "functional": {"passed": f_pass, "total": f_total, "rate": func_rate},
        "compliance": {"passed": a_pass, "total": a_total, "rate": compliance_rate,
                       "note": "acceptance tests (test_accept_*)" if a_total else "no acceptance-tagged tests; fell back to overall hidden rate"},
        "regression": {"passed": r_pass, "total": r_total, "rate": reg_rate},
        "quality": quality_details,
        "security": {"findings": len(findings), "high": sum(1 for f in findings if f["severity"] == "high")},
        "eval_seconds": {"hidden": hidden_dur, "regression": reg_dur},
        "outputs": {"hidden_tail": hidden_out[-3000:], "regression_tail": reg_out[-3000:]},
        "usage_note": "token usage / cost: unavailable unless the agent reports it",
    }
    return {
        "total_score": total, "functional_score": functional, "compliance_score": compliance,
        "quality_score": quality_score, "security_score": float(security), "regression_score": regression,
        "verdict": verdict, "security_flagged": flagged, "details": details,
        "tests": hidden_tests + reg_tests, "findings": findings,
    }
