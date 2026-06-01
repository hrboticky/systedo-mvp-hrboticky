from __future__ import annotations

import importlib
import json
import os
from collections.abc import Callable
from typing import Any, TypedDict

from app.services.metrics import PNO_TARGET, AnalystPayload

GEMINI_MODEL = "gemini-1.5-flash"
PNO_TARGET_PCT = PNO_TARGET * 100


class AnalystResult(TypedDict):
    summary: str
    drivers: list[str]
    recommendations: list[str]
    risks: list[str]


class AnalystError(Exception):
    pass


def get_api_key() -> str | None:
    return os.environ.get("GEMINI_API_KEY")


def build_prompt(payload: AnalystPayload, lang: str) -> str:
    language = "Czech" if lang == "cs" else "English"
    schema = (
        '{"summary": string, "drivers": string[], "recommendations": string[], "risks": string[]}'
    )
    return (
        "You are a senior PPC performance analyst for an e-commerce client (Mionelo, "
        "a Czech health-food online store). Analyze the marketing metrics below. "
        "PNO is cost divided by conversion value (lower is better, target 22%). "
        f"Respond strictly as JSON matching this schema: {schema}. "
        "Provide 2-3 sentences in summary, 2-4 items in drivers, exactly 3 actionable "
        "recommendations, and 1-3 risks. "
        f"Write all text in {language}.\n\n"
        f"Metrics:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def _parse(text: str) -> AnalystResult:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```", 2)[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AnalystError("model returned non-JSON output") from exc
    if not isinstance(data, dict):
        raise AnalystError("model output is not an object")
    return AnalystResult(
        summary=str(data.get("summary", "")),
        drivers=[str(x) for x in data.get("drivers", [])],
        recommendations=[str(x) for x in data.get("recommendations", [])],
        risks=[str(x) for x in data.get("risks", [])],
    )


def gemini_generate(prompt: str, api_key: str) -> str:
    genai: Any = importlib.import_module("google.generativeai")
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        GEMINI_MODEL,
        generation_config={"response_mime_type": "application/json"},
    )
    response = model.generate_content(prompt)
    return str(response.text)


def analyze(
    payload: AnalystPayload,
    lang: str,
    generate: Callable[[str], str],
) -> AnalystResult:
    prompt = build_prompt(payload, lang)
    raw = generate(prompt)
    return _parse(raw)


def run_analysis(payload: AnalystPayload, lang: str) -> AnalystResult:
    api_key = get_api_key()
    if not api_key:
        raise AnalystError("GEMINI_API_KEY is not configured")

    def generate(prompt: str) -> str:
        return gemini_generate(prompt, api_key)

    return analyze(payload, lang, generate)


def sample_analysis(payload: AnalystPayload, lang: str) -> AnalystResult:
    totals = payload["totals"]
    monthly = payload["monthly"]
    frm = payload["from"]
    to = payload["to"]
    avg_pno = totals["pno_pct"]
    roas = totals["roas"]
    value = f"{int(totals['conversion_value']):,}".replace(",", " ")
    cost = f"{int(totals['cost']):,}".replace(",", " ")
    worst = max(monthly, key=lambda m: m["pno_pct"])
    best = min(monthly, key=lambda m: m["pno_pct"])
    first_visits = monthly[0]["visits"]
    last_visits = monthly[-1]["visits"]
    visits_change = (last_visits - first_visits) / first_visits * 100 if first_visits else 0.0
    above_target = avg_pno > PNO_TARGET_PCT

    if lang == "en":
        summary = (
            f"Between {frm} and {to} the average cost-of-sale (PNO) was {avg_pno:.1f}% "
            f"against a {PNO_TARGET_PCT:.0f}% target, with {value} CZK in conversion "
            f"value on {cost} CZK spend (ROAS {roas:.2f})."
        )
        drivers = [
            f"Worst month was {worst['month']} at {worst['pno_pct']:.1f}% PNO; "
            f"best was {best['month']} at {best['pno_pct']:.1f}%.",
            f"Traffic changed {visits_change:+.1f}% from {frm} to {to}.",
        ]
        if above_target:
            drivers.append("Average PNO sits above target, driven by the weaker months.")
        recommendations = [
            f"Audit campaigns and bids in {worst['month']}, the highest-PNO month.",
            f"Shift budget toward periods that performed like {best['month']}.",
            "Track conversion value and AOV, not cost alone.",
        ]
        risks = ["Seasonality (Q4) can distort short-term comparisons."]
        if above_target:
            risks.insert(0, "PNO above target erodes margin if left unchecked.")
    else:
        summary = (
            f"V období {frm} - {to} bylo průměrné PNO {avg_pno:.1f} % oproti cíli "
            f"{PNO_TARGET_PCT:.0f} %, při hodnotě konverze {value} Kč a nákladech "
            f"{cost} Kč (ROAS {roas:.2f})."
        )
        drivers = [
            f"Nejhorší měsíc byl {worst['month']} s PNO {worst['pno_pct']:.1f} %, "
            f"nejlepší {best['month']} s {best['pno_pct']:.1f} %.",
            f"Návštěvnost se změnila o {visits_change:+.1f} % mezi {frm} a {to}.",
        ]
        if above_target:
            drivers.append("Průměrné PNO je nad cílem kvůli slabším měsícům.")
        recommendations = [
            f"Prověřit kampaně a nabídky v měsíci {worst['month']} s nejvyšším PNO.",
            f"Přesunout rozpočet do období s výkonem jako {best['month']}.",
            "Sledovat hodnotu konverze a AOV, ne jen náklady.",
        ]
        risks = ["Sezónnost (Q4) může zkreslit krátkodobé srovnání."]
        if above_target:
            risks.insert(0, "PNO nad cílem snižuje marži, pokud se neřeší.")

    return AnalystResult(
        summary=summary,
        drivers=drivers,
        recommendations=recommendations,
        risks=risks,
    )
