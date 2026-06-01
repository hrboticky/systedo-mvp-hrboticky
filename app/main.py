from __future__ import annotations

import logging
import time
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.i18n import normalize_lang, translator
from app.services import analyst, metrics

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
logger = logging.getLogger("uvicorn.error")

ALLOWED_PERIODS = (3, 6, 12)
RATE_LIMIT = 8
RATE_WINDOW_SECONDS = 60.0
_request_log: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    months = metrics.load_metrics()
    logger.info("startup: %d months of metrics loaded", len(months))
    yield
    _request_log.clear()
    logger.info("shutdown: in-memory state cleared")


app = FastAPI(title="Systedo Mionelo Reporting", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def base_context(request: Request, lang: str, page: str) -> dict[str, Any]:
    normalized = normalize_lang(lang)
    return {
        "request": request,
        "lang": normalized,
        "t": translator(normalized),
        "page": page,
        "other_lang": "en" if normalized == "cs" else "cs",
    }


def _rate_limited(client: str) -> bool:
    now = time.monotonic()
    history = [ts for ts in _request_log[client] if now - ts < RATE_WINDOW_SECONDS]
    history.append(now)
    _request_log[client] = history
    return len(history) > RATE_LIMIT


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def index(lang: str = "cs") -> RedirectResponse:
    return RedirectResponse(url=f"/dashboard?lang={normalize_lang(lang)}")


@app.get("/dashboard")
def dashboard(request: Request, lang: str = "cs", months: int = 12) -> HTMLResponse:
    period_months = months if months in ALLOWED_PERIODS else 12
    data = metrics.load_metrics()
    period = metrics.select_period(data, period_months)
    context = base_context(request, lang, "dashboard")
    context.update(
        {
            "months": period_months,
            "allowed_periods": ALLOWED_PERIODS,
            "kpis": metrics.build_kpis(period),
            "totals": metrics.period_totals(period),
            "series": metrics.chart_series(period),
        }
    )
    return templates.TemplateResponse(request, "dashboard.html", context)


@app.get("/clanek")
def article(request: Request, lang: str = "cs") -> HTMLResponse:
    context = base_context(request, lang, "article")
    return templates.TemplateResponse(request, "clanek.html", context)


@app.get("/analyst")
def analyst_page(request: Request, lang: str = "cs", months: int = 12) -> HTMLResponse:
    period_months = months if months in ALLOWED_PERIODS else 12
    context = base_context(request, lang, "analyst")
    context.update(
        {
            "months": period_months,
            "allowed_periods": ALLOWED_PERIODS,
            "analyst_enabled": analyst.get_api_key() is not None,
        }
    )
    return templates.TemplateResponse(request, "analyst.html", context)


@app.post("/api/analyze")
async def api_analyze(request: Request) -> JSONResponse:
    client = request.client.host if request.client else "unknown"
    if _rate_limited(client):
        return JSONResponse({"error": "rate_limited"}, status_code=429)

    body = await request.json()
    raw_months = body.get("months", 12)
    months = raw_months if raw_months in ALLOWED_PERIODS else 12
    lang = normalize_lang(body.get("lang"))

    data = metrics.load_metrics()
    period = metrics.select_period(data, months)
    payload = metrics.analyst_payload(period)

    if analyst.get_api_key() is None:
        result = analyst.sample_analysis(payload, lang)
        return JSONResponse({**dict(result), "demo": True})

    try:
        result = analyst.run_analysis(payload, lang)
    except analyst.AnalystError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)

    return JSONResponse({**dict(result), "demo": False})
