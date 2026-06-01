from __future__ import annotations

from collections.abc import Callable

DEFAULT_LANG = "cs"
SUPPORTED_LANGS = ("cs", "en")

TRANSLATIONS: dict[str, dict[str, str]] = {
    "cs": {
        "brand": "Systedo · Mionelo Reporting",
        "nav_dashboard": "Dashboard",
        "nav_article": "Článek",
        "nav_analyst": "AI Analytik",
        "lang_switch": "EN",
        "dashboard_title": "Přehled výkonu — Mionelo",
        "dashboard_subtitle": "Výkon PPC kampaní klienta Mionelo. Data jsou ilustrativní.",
        "period_label": "Období",
        "period_3": "3 měsíce",
        "period_6": "6 měsíců",
        "period_12": "12 měsíců",
        "kpi_visits": "Návštěvy",
        "kpi_cost": "Náklady",
        "kpi_conversions": "Konverze",
        "kpi_conversion_value": "Hodnota konverze",
        "kpi_pno": "PNO",
        "vs_previous": "vs. předchozí měsíc",
        "chart_traffic": "Návštěvy v čase",
        "chart_money": "Náklady vs. hodnota konverze",
        "chart_pno": "Vývoj PNO (%)",
        "to_analyst": "Analyzovat pomocí AI",
        "analyst_title": "AI Performance Analytik",
        "analyst_subtitle": (
            "Pošle metriky zvoleného období do modelu Gemini a vrátí "
            "srozumitelné shrnutí a doporučení."
        ),
        "analyst_run": "Spustit analýzu",
        "analyst_running": "Analyzuji…",
        "analyst_summary": "Shrnutí",
        "analyst_drivers": "Co výkon ovlivnilo",
        "analyst_recommendations": "Doporučení",
        "analyst_risks": "Rizika",
        "analyst_demo": (
            "Ukázkový režim (bez GEMINI_API_KEY) — výstup je odvozený z metrik, "
            "ne z živého LLM. Nastavte klíč pro živou analýzu."
        ),
        "analyst_how_title": "Jak to funguje",
        "analyst_how_body": (
            "Endpoint na serveru sestaví prompt z metrik a zavolá Gemini 1.5 Flash "
            "s vynuceným JSON výstupem. API klíč zůstává na serveru. Web vznikl "
            "AI-asistovaným vývojem (Claude Code, TDD, ruff, mypy)."
        ),
        "footer": "Ilustrativní projekt k pozici AI Vibecoder.",
        "currency": "Kč",
    },
    "en": {
        "brand": "Systedo · Mionelo Reporting",
        "nav_dashboard": "Dashboard",
        "nav_article": "Article",
        "nav_analyst": "AI Analyst",
        "lang_switch": "CS",
        "dashboard_title": "Performance Overview — Mionelo",
        "dashboard_subtitle": "PPC performance for the client Mionelo. Data is illustrative.",
        "period_label": "Period",
        "period_3": "3 months",
        "period_6": "6 months",
        "period_12": "12 months",
        "kpi_visits": "Visits",
        "kpi_cost": "Cost",
        "kpi_conversions": "Conversions",
        "kpi_conversion_value": "Conversion value",
        "kpi_pno": "Cost-of-sale (PNO)",
        "vs_previous": "vs. previous month",
        "chart_traffic": "Visits over time",
        "chart_money": "Cost vs. conversion value",
        "chart_pno": "Cost-of-sale trend (%)",
        "to_analyst": "Analyze with AI",
        "analyst_title": "AI Performance Analyst",
        "analyst_subtitle": (
            "Sends the selected period metrics to Gemini and returns a readable "
            "summary and recommendations."
        ),
        "analyst_run": "Run analysis",
        "analyst_running": "Analyzing…",
        "analyst_summary": "Summary",
        "analyst_drivers": "What moved performance",
        "analyst_recommendations": "Recommendations",
        "analyst_risks": "Risks",
        "analyst_demo": (
            "Demo mode (no GEMINI_API_KEY) — the output is derived from the metrics, "
            "not a live LLM. Set the key for live analysis."
        ),
        "analyst_how_title": "How it works",
        "analyst_how_body": (
            "A server endpoint builds a prompt from the metrics and calls Gemini 1.5 "
            "Flash with forced JSON output. The API key stays on the server. This site "
            "was built with AI-assisted development (Claude Code, TDD, ruff, mypy)."
        ),
        "footer": "Illustrative project for the AI Vibecoder position.",
        "currency": "CZK",
    },
}


def normalize_lang(lang: str | None) -> str:
    if lang in SUPPORTED_LANGS:
        return lang
    return DEFAULT_LANG


def translator(lang: str) -> Callable[[str], str]:
    table = TRANSLATIONS[normalize_lang(lang)]

    def translate(key: str) -> str:
        return table.get(key, key)

    return translate
