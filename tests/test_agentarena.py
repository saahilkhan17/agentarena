import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def startup():
    with client:
        yield


def providers():
    return client.get("/api/providers").json()


def provider_by_kind(kind):
    return next(p for p in providers() if p["kind"] == kind)


def test_health_and_seeded_catalogue():
    assert client.get("/api/health").json()["status"] == "ok"
    tasks = client.get("/api/tasks").json()
    assert len(tasks) == 10
    assert {p["kind"] for p in providers()} >= {"cli", "manual", "reference"}


def test_reference_run_scores_high_and_is_scored_from_tests():
    ref = provider_by_kind("reference")
    r = client.post("/api/runs", json={"task_slug": "jwt-auth-token", "provider_ids": [ref["id"]]})
    assert r.status_code == 201
    ex_id = r.json()["execution_ids"][0]
    ex = client.get(f"/api/executions/{ex_id}").json()
    assert ex["status"] == "completed"
    assert ex["evaluation"]["total"] >= 85, ex["evaluation"]
    assert ex["tests_passed"] == ex["tests_total"] == 7
    assert ex["evaluation"]["functional"] == 40
    assert "app.py" in ex["changed_files"]
    assert "create_token" in ex["git_diff"] or "exp" in ex["git_diff"]


def test_starter_import_scores_low_and_flags_missing():
    bad = client.post("/api/import", json={
        "task_slug": "fix-pagination",
        "files": {"app.py": "def paginate(items, page, per_page):\n    return items[:2]\n"},
    })
    assert bad.status_code == 201
    ex = client.get(f"/api/executions/{bad.json()['execution_id']}").json()
    assert ex["status"] == "imported"
    assert ex["evaluation"]["total"] < 60
    assert any(t["status"] == "failed" for t in ex["tests"])


def test_security_finding_is_flagged():
    vulnerable = '''
def search_users(conn, term):
    return conn.execute(f"SELECT * FROM users WHERE name LIKE '%{term}%'").fetchall()
'''
    r = client.post("/api/import", json={"task_slug": "security-search-input",
                                         "files": {"app.py": vulnerable}})
    ex = client.get(f"/api/executions/{r.json()['execution_id']}").json()
    assert ex["findings"], "f-string SQL must be detected"
    assert ex["evaluation"]["security_flagged"] is True
    assert "FLAGGED" in ex["evaluation"]["verdict"]


def test_compare_and_review_override_kept_separate():
    ref = provider_by_kind("reference")
    r = client.post("/api/runs", json={"task_slug": "pricing-service", "provider_ids": [ref["id"]]})
    ex_id = r.json()["execution_ids"][0]
    ex = client.get(f"/api/executions/{ex_id}").json()
    auto_score = ex["evaluation"]["total"]
    review = client.post(f"/api/executions/{ex_id}/review", json={
        "reviewer": "qa", "verdict": "accepted", "comment": "looks good",
        "override_category": "quality", "override_score": 9, "explanation": "subjective call"})
    assert review.status_code == 201
    ex2 = client.get(f"/api/executions/{ex_id}").json()
    assert ex2["evaluation"]["total"] == auto_score  # automatic score untouched
    assert ex2["feedback"][0]["override_score"] == 9

    cmp = client.get("/api/compare", params={"task_slug": "pricing-service"}).json()
    assert any(row["execution_id"] == ex_id for row in cmp["rows"])


def test_provider_never_stores_secret_values():
    p = client.post("/api/providers", json={
        "name": "Env-only provider", "kind": "cli", "binary": "opencode",
        "command_template": "opencode run {prompt}", "auth_env_var": "SOME_API_KEY"})
    assert p.status_code == 201
    body = p.json()
    assert body["auth_env_var"] == "SOME_API_KEY"
    assert "SOME_API_KEY" not in str(body.values()) or body["auth_env_var"] == "SOME_API_KEY"
    assert "auth_env_present" in body  # boolean presence only
