import os
import tempfile
import uuid

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models
from app.db import Base
from app.main import app, seed

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def startup():
    with client:
        yield


def list_providers():
    return client.get("/api/providers").json()


def provider_by_kind(kind):
    return next(p for p in list_providers() if p["kind"] == kind)


def unique_name(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


@pytest.fixture(scope="module")
def jwt_run():
    ref = provider_by_kind("reference")
    r = client.post("/api/runs", json={"task_slug": "jwt-auth-token", "provider_ids": [ref["id"]]})
    assert r.status_code == 201
    return r.json()


@pytest.fixture(scope="module")
def pricing_run():
    ref = provider_by_kind("reference")
    r = client.post("/api/runs", json={"task_slug": "pricing-service", "provider_ids": [ref["id"]]})
    assert r.status_code == 201
    return r.json()


@pytest.fixture(scope="module")
def starter_import():
    r = client.post("/api/import", json={
        "task_slug": "fix-pagination",
        "files": {"app.py": "def paginate(items, page, per_page):\n    return items[:2]\n"},
    })
    assert r.status_code == 201
    return r.json()


@pytest.fixture(scope="module")
def security_import():
    vulnerable = '''
def search_users(conn, term):
    return conn.execute(f"SELECT * FROM users WHERE name LIKE '%{term}%'").fetchall()
'''
    r = client.post("/api/import", json={
        "task_slug": "security-search-input",
        "files": {"app.py": vulnerable},
    })
    assert r.status_code == 201
    return r.json()


# -------------------- pages & static files --------------------
def test_root_serves_index_html_with_results_link():
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "AgentArena" in r.text
    assert 'href="/results"' in r.text


def test_results_page_serves_self_contained_dashboard():
    r = client.get("/results")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Results Dashboard" in r.text
    assert 'fetch("/api/dashboard"' in r.text
    assert "SAMPLE PREVIEW" in r.text
    assert "data-theme" in r.text
    assert "localStorage" in r.text
    # ensure no external CDN dependencies
    assert "https://" not in r.text
    assert "http://" not in r.text or "http://127.0.0.1" in r.text


def test_dashboard_alias_serves_same_html():
    r_dash = client.get("/dashboard")
    r_res = client.get("/results")
    assert r_dash.status_code == 200
    assert "text/html" in r_dash.headers["content-type"]
    assert r_dash.text == r_res.text


def test_static_assets_served():
    for path, mime in [
        ("/static/style.css", "text/css"),
        ("/static/app.js", "javascript"),
        ("/static/results.html", "text/html"),
    ]:
        r = client.get(path)
        assert r.status_code == 200, path
        assert mime in r.headers["content-type"]


def test_static_missing_returns_404():
    assert client.get("/static/does-not-exist.js").status_code == 404


# -------------------- health, seeding & dashboard API --------------------
def test_health_and_seeded_catalogue():
    assert client.get("/api/health").json()["status"] == "ok"
    tasks = client.get("/api/tasks").json()
    assert len(tasks) == 18
    assert {p["kind"] for p in list_providers()} >= {"cli", "manual", "reference"}


def test_seed_adds_missing_tasks_without_touching_existing():
    tmp_db = tempfile.mkdtemp()
    engine = create_engine(f"sqlite:///{tmp_db}/seed.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session_cls = sessionmaker(bind=engine)
    db = session_cls()
    try:
        sentinel = models.BenchmarkTask(
            slug="fix-pagination",
            name="CUSTOM EXISTING NAME",
            category="Custom",
            difficulty="easy",
            description="keep me",
            requirements=[],
            acceptance_criteria=[],
            max_execution_seconds=60,
            path="custom",
        )
        db.add(sentinel)
        db.commit()

        seed(db)

        all_tasks = db.query(models.BenchmarkTask).all()
        assert len(all_tasks) == 18
        existing = db.query(models.BenchmarkTask).filter_by(slug="fix-pagination").one()
        assert existing.name == "CUSTOM EXISTING NAME"
        assert existing.description == "keep me"
    finally:
        db.close()
        engine.dispose()


def test_api_dashboard_shape(jwt_run):
    r = client.get("/api/dashboard")
    assert r.status_code == 200
    body = r.json()
    expected_keys = {
        "total_evaluations",
        "total_executions",
        "available_agents",
        "completed_runs",
        "average_score",
        "success_rate",
        "tasks",
        "recent_failures",
        "recent",
    }
    assert expected_keys <= set(body.keys())
    assert body["tasks"] == 18
    assert body["total_executions"] >= 1
    assert isinstance(body["recent"], list)
    assert isinstance(body["recent_failures"], list)


# -------------------- providers --------------------
def test_providers_list():
    r = client.get("/api/providers")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and len(data) >= 4
    first = data[0]
    for key in ("id", "name", "kind", "enabled", "available", "auth_env_present"):
        assert key in first


def test_provider_never_stores_secret_values():
    name = unique_name("Env-only provider")
    p = client.post("/api/providers", json={
        "name": name, "kind": "cli", "binary": "opencode",
        "command_template": "opencode run {prompt}", "auth_env_var": "SOME_API_KEY",
    })
    assert p.status_code == 201
    body = p.json()
    assert body["auth_env_var"] == "SOME_API_KEY"
    assert "auth_env_present" in body


def test_create_provider_duplicate_409():
    name = unique_name("Dup provider")
    payload = {"name": name, "kind": "cli", "binary": "nonexistent-cli"}
    assert client.post("/api/providers", json=payload).status_code == 201
    dup = client.post("/api/providers", json=payload)
    assert dup.status_code == 409


def test_patch_provider():
    name = unique_name("Patch provider")
    created = client.post("/api/providers", json={
        "name": name, "kind": "cli", "binary": "old-bin", "enabled": True,
    }).json()
    patched = client.patch(f"/api/providers/{created['id']}", json={
        "enabled": False,
        "binary": "new-bin",
        "command_template": "new-bin {prompt}",
        "auth_env_var": "TEST_KEY_NAME",
    })
    assert patched.status_code == 200
    body = patched.json()
    assert body["enabled"] is False
    assert body["binary"] == "new-bin"
    assert body["command_template"] == "new-bin {prompt}"
    assert body["auth_env_var"] == "TEST_KEY_NAME"


def test_patch_provider_not_found_404():
    assert client.patch("/api/providers/999999", json={"enabled": False}).status_code == 404


def test_test_provider_endpoint():
    ref = provider_by_kind("reference")
    r = client.post(f"/api/providers/{ref['id']}/test")
    assert r.status_code == 200
    body = r.json()
    assert body["provider_id"] == ref["id"]
    assert "available" in body
    assert "detail" in body


def test_test_provider_not_found_404():
    assert client.post("/api/providers/999999/test").status_code == 404


# -------------------- tasks --------------------
def test_tasks_list_returns_18_with_expected_fields():
    r = client.get("/api/tasks")
    assert r.status_code == 200
    tasks = r.json()
    assert len(tasks) == 18
    for t in tasks:
        for key in ("id", "slug", "name", "category", "difficulty", "requirements", "acceptance_criteria"):
            assert key in t


def test_get_task_by_slug():
    r = client.get("/api/tasks/jwt-auth-token")
    assert r.status_code == 200
    body = r.json()
    assert body["slug"] == "jwt-auth-token"
    assert body["difficulty"] in ("easy", "medium", "hard")


def test_get_task_not_found_404():
    assert client.get("/api/tasks/no-such-task-slug").status_code == 404


# -------------------- runs & reruns --------------------
def test_reference_run_scores_high_and_is_scored_from_tests(jwt_run):
    ex_id = jwt_run["execution_ids"][0]
    ex = client.get(f"/api/executions/{ex_id}").json()
    assert ex["status"] == "completed"
    assert ex["evaluation"]["total"] >= 85, ex["evaluation"]
    assert ex["tests_passed"] == ex["tests_total"] == 7
    assert ex["evaluation"]["functional"] == 40
    assert "app.py" in ex["changed_files"]
    assert "create_token" in ex["git_diff"] or "exp" in ex["git_diff"]


def test_runs_list_contains_created_run(jwt_run):
    r = client.get("/api/runs")
    assert r.status_code == 200
    runs = r.json()
    assert any(run["id"] == jwt_run["run_id"] for run in runs)


def test_get_run_by_id(jwt_run):
    r = client.get(f"/api/runs/{jwt_run['run_id']}")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == jwt_run["run_id"]
    assert body["task_slug"] == "jwt-auth-token"
    assert len(body["executions"]) == 1


def test_get_run_not_found_404():
    assert client.get("/api/runs/999999").status_code == 404


def test_create_run_unknown_task_404():
    ref = provider_by_kind("reference")
    r = client.post("/api/runs", json={"task_slug": "missing-task", "provider_ids": [ref["id"]]})
    assert r.status_code == 404


def test_create_run_unknown_provider_404():
    r = client.post("/api/runs", json={"task_slug": "fix-pagination", "provider_ids": [999999]})
    assert r.status_code == 404


def test_create_run_disabled_provider_400():
    p = client.post("/api/providers", json={
        "name": unique_name("Disabled provider"),
        "kind": "cli",
        "binary": "echo",
        "enabled": False,
    }).json()
    r = client.post("/api/runs", json={"task_slug": "fix-pagination", "provider_ids": [p["id"]]})
    assert r.status_code == 400


def test_rerun_existing_run(pricing_run):
    r = client.post(f"/api/runs/{pricing_run['run_id']}/rerun")
    assert r.status_code == 201
    body = r.json()
    assert body["run_id"] != pricing_run["run_id"]
    assert len(body["execution_ids"]) == 1
    ex = client.get(f"/api/executions/{body['execution_ids'][0]}").json()
    assert ex["status"] == "completed"


def test_rerun_not_found_404():
    assert client.post("/api/runs/999999/rerun").status_code == 404


# -------------------- manual import --------------------
def test_starter_import_scores_low_and_flags_missing(starter_import):
    ex = client.get(f"/api/executions/{starter_import['execution_id']}").json()
    assert ex["status"] == "imported"
    assert ex["evaluation"]["total"] < 60
    assert any(t["status"] == "failed" for t in ex["tests"])


def test_import_missing_patch_and_files_400():
    r = client.post("/api/import", json={"task_slug": "fix-pagination"})
    assert r.status_code == 400


def test_import_unknown_task_404():
    r = client.post("/api/import", json={
        "task_slug": "does-not-exist",
        "files": {"app.py": "x = 1\n"},
    })
    assert r.status_code == 404


def test_security_finding_is_flagged(security_import):
    ex = client.get(f"/api/executions/{security_import['execution_id']}").json()
    assert ex["findings"], "f-string SQL must be detected"
    assert ex["evaluation"]["security_flagged"] is True
    assert "FLAGGED" in ex["evaluation"]["verdict"]


# -------------------- executions, review, compare, report --------------------
def test_get_execution_detail_shape(jwt_run):
    ex_id = jwt_run["execution_ids"][0]
    r = client.get(f"/api/executions/{ex_id}")
    assert r.status_code == 200
    body = r.json()
    for key in ("id", "logs", "git_diff", "tests", "findings", "evaluation", "artifacts", "feedback"):
        assert key in body


def test_get_execution_not_found_404():
    assert client.get("/api/executions/999999").status_code == 404


def test_compare_and_review_override_kept_separate(pricing_run):
    ex_id = pricing_run["execution_ids"][0]
    ex = client.get(f"/api/executions/{ex_id}").json()
    auto_score = ex["evaluation"]["total"]
    review = client.post(f"/api/executions/{ex_id}/review", json={
        "reviewer": "qa", "verdict": "accepted", "comment": "looks good",
        "override_category": "quality", "override_score": 9, "explanation": "subjective call",
    })
    assert review.status_code == 201
    ex2 = client.get(f"/api/executions/{ex_id}").json()
    assert ex2["evaluation"]["total"] == auto_score  # automatic score untouched
    assert ex2["feedback"][0]["override_score"] == 9

    cmp = client.get("/api/compare", params={"task_slug": "pricing-service"}).json()
    assert any(row["execution_id"] == ex_id for row in cmp["rows"])


def test_review_execution_not_found_404():
    r = client.post("/api/executions/999999/review", json={"reviewer": "qa", "verdict": "accepted"})
    assert r.status_code == 404


def test_compare_unknown_task_404():
    assert client.get("/api/compare", params={"task_slug": "no-such-task"}).status_code == 404


def test_export_execution_report_attachment(jwt_run):
    ex_id = jwt_run["execution_ids"][0]
    r = client.get(f"/api/executions/{ex_id}/report")
    assert r.status_code == 200
    cd = r.headers.get("content-disposition", "")
    assert "attachment" in cd
    assert f"agentarena-execution-{ex_id}.json" in cd
    assert r.json()["id"] == ex_id


def test_export_report_not_found_404():
    assert client.get("/api/executions/999999/report").status_code == 404
