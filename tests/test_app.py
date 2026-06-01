from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import main
from app.services import analyst

client = TestClient(main.app, follow_redirects=False)


@pytest.fixture(autouse=True)
def _reset_rate_limit() -> None:
    main._request_log.clear()


def test_index_redirects_to_dashboard() -> None:
    res = client.get("/")
    assert res.status_code in (302, 307)
    assert "/dashboard" in res.headers["location"]


def test_healthz() -> None:
    assert client.get("/healthz").json() == {"status": "ok"}


def test_lifespan_startup_and_shutdown() -> None:
    with TestClient(main.app) as scoped:
        assert scoped.get("/healthz").status_code == 200


def test_pages_render() -> None:
    assert client.get("/dashboard?lang=cs").status_code == 200
    assert client.get("/dashboard?lang=en&months=6").status_code == 200
    assert client.get("/clanek?lang=cs").status_code == 200
    assert client.get("/analyst?lang=en").status_code == 200


def test_article_has_internal_links() -> None:
    html = client.get("/clanek?lang=cs").text
    assert "/dashboard?lang=cs" in html
    assert "/analyst?lang=cs" in html
    assert "mionelo.cz/seminka" in html


def test_analyze_live_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def fake(payload: dict[str, object], lang: str) -> analyst.AnalystResult:
        return analyst.AnalystResult(
            summary="s", drivers=["d"], recommendations=["a", "b", "c"], risks=["r"]
        )

    monkeypatch.setattr(analyst, "run_analysis", fake)
    res = client.post("/api/analyze", json={"months": 6, "lang": "cs"})
    assert res.status_code == 200
    body = res.json()
    assert body["recommendations"] == ["a", "b", "c"]
    assert body["demo"] is False


def test_analyze_demo_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = client.post("/api/analyze", json={"months": 6, "lang": "en"})
    assert res.status_code == 200
    body = res.json()
    assert body["demo"] is True
    assert len(body["recommendations"]) == 3
    assert body["summary"]


def test_analyze_handles_live_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def boom(payload: dict[str, object], lang: str) -> analyst.AnalystResult:
        raise analyst.AnalystError("model returned non-JSON output")

    monkeypatch.setattr(analyst, "run_analysis", boom)
    res = client.post("/api/analyze", json={"months": 12, "lang": "cs"})
    assert res.status_code == 503
    assert "error" in res.json()


def test_analyze_rate_limited(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        analyst,
        "run_analysis",
        lambda payload, lang: analyst.AnalystResult(
            summary="s", drivers=[], recommendations=[], risks=[]
        ),
    )
    statuses = [client.post("/api/analyze", json={"months": 3}).status_code for _ in range(12)]
    assert 429 in statuses
