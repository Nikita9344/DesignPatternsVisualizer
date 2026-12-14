"""HTTP behaviour of the JSON API and the page it serves."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.schemas import ROLE_INFO, Pattern


def test_index_serves_html(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Design Patterns Visualizer" in response.text


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_roles_carry_label_and_meaning_for_every_role(client: TestClient) -> None:
    payload = client.get("/api/roles").json()
    assert set(payload) == {role.value for role in ROLE_INFO}
    for entry in payload.values():
        assert set(entry) == {"label", "meaning"}
        assert entry["label"] and entry["meaning"]


def test_list_patterns(client: TestClient, patterns: list[Pattern]) -> None:
    payload = client.get("/api/patterns").json()
    assert [entry["id"] for entry in payload] == [pattern.id for pattern in patterns]
    for entry in payload:
        assert set(entry) == {"id", "name", "category", "intent", "step_count"}


def test_get_pattern_returns_everything_the_ui_renders(client: TestClient) -> None:
    payload = client.get("/api/patterns/singleton").json()
    assert payload["name"] == "Singleton"
    for key in ("steps", "facts", "related", "lanes", "trace", "expected_output"):
        assert key in payload
    step = payload["steps"][0]
    assert {"files", "structure", "options", "reveal", "trace_upto", "teaches"} <= set(step)
    assert step["files"][0]["name"] == "AppConfig.java"
    assert step["structure"]["nodes"][0]["id"] == "AppConfig"


def test_unknown_pattern_is_a_helpful_404(client: TestClient) -> None:
    # Not a Gang of Four pattern, so it stays unknown once all 22 are built.
    response = client.get("/api/patterns/interpreter-of-dreams")
    assert response.status_code == 404
    detail = response.json()["detail"]
    assert "interpreter-of-dreams" in detail
    assert "singleton" in detail


def test_static_assets_are_served(client: TestClient) -> None:
    for path in ("/static/css/styles.css", "/static/js/app.js"):
        assert client.get(path).status_code == 200, path
