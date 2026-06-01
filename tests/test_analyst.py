from __future__ import annotations

import pytest

from app.services import analyst, metrics

SAMPLE = (
    '{"summary": "ok", "drivers": ["a", "b"], "recommendations": ["x", "y", "z"], "risks": ["r"]}'
)


def _payload() -> metrics.AnalystPayload:
    period = metrics.select_period(metrics.load_metrics(), 3)
    return metrics.analyst_payload(period)


def test_build_prompt_contains_language_and_metrics() -> None:
    prompt = analyst.build_prompt(_payload(), "en")
    assert "English" in prompt
    assert "PNO" in prompt
    assert "conversion_value" in prompt
    prompt_cs = analyst.build_prompt(_payload(), "cs")
    assert "Czech" in prompt_cs


def test_parse_handles_plain_and_fenced_json() -> None:
    result = analyst.analyze(_payload(), "cs", lambda _prompt: SAMPLE)
    assert result["summary"] == "ok"
    assert result["recommendations"] == ["x", "y", "z"]
    fenced = analyst.analyze(_payload(), "cs", lambda _prompt: f"```json\n{SAMPLE}\n```")
    assert fenced["drivers"] == ["a", "b"]


def test_parse_rejects_non_json() -> None:
    with pytest.raises(analyst.AnalystError):
        analyst.analyze(_payload(), "cs", lambda _prompt: "not json at all")


def test_run_analysis_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(analyst.AnalystError):
        analyst.run_analysis(_payload(), "cs")


def test_sample_analysis_is_metric_aware_and_bilingual() -> None:
    payload = _payload()
    cs = analyst.sample_analysis(payload, "cs")
    en = analyst.sample_analysis(payload, "en")
    assert len(cs["recommendations"]) == 3
    assert len(en["recommendations"]) == 3
    assert cs["summary"] and en["summary"]
    assert cs["risks"] and en["risks"]
    assert str(payload["to"]) in cs["summary"]
