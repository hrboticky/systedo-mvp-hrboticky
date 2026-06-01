# Mionelo Reporting — AI Vibecoder task

A three-page web app for the AI Vibecoder assignment. One task per page, linked by a shared nav.

I used a single fictional client throughout — **Mionelo**, a real Czech health-food e-shop — so the
pages hang together: a PPC performance dashboard, a blog article for that client, and an AI analyst
that reads the dashboard data.

- **Dashboard** (`/dashboard`) — Visits, Cost, Conversions, Conversion value and PNO, with
  month-over-month deltas, charts, and a 3/6/12-month switch. The data is made up but consistent
  (`PNO = cost / conversion_value`, `conversion_value = conversions × AOV`).
- **Article** (`/clanek`, Czech) — a blog post in Mionelo's style with the usual structure
  (headings, FAQ, CTA, meta tags) and internal links to the other pages and to real shop categories.
- **AI analyst** (`/analyst`) — sends the selected period to Gemini and shows a summary, what moved
  the numbers, recommendations and risks. There's a short "how it works" note on the page itself.

UI is CZ/EN (`?lang=cs|en`, default CZ); the article stays Czech since mionelo.cz is a Czech site.

## Stack

- **FastAPI** for the backend — one Python service handles all three pages and the LLM call, so the
  API key never leaves the server.
- **Jinja2 + Tailwind + Chart.js** (both via CDN) for the UI. No build step, server-rendered, plenty
  for this scope.
- **Gemini 1.5 Flash** for the analyst (free tier, JSON output).
- **uv, ruff, mypy (strict), pytest** for tooling.

## Run it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000.

The Gemini key is optional. Without it the analyst falls back to a clearly-labelled demo answer
computed from the metrics, so every page works out of the box. To get live answers, drop a free
[Google AI Studio](https://aistudio.google.com/) key into `.env`:

```bash
cp .env.example .env   # set GEMINI_API_KEY
```

## Stopping it

If it's running in the foreground, just hit **Ctrl+C**. Uvicorn shuts down gracefully: it stops
taking new requests, lets the in-flight ones finish, runs the app's shutdown hook (which clears the
in-memory rate-limit state), and exits. You'll see it in the log:

```
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     shutdown: in-memory state cleared
INFO:     Application shutdown complete.
```

If you started it in the background, send the same signal by PID or name — both are graceful:

```bash
kill -TERM <pid>      # or: pkill -f "uvicorn app.main:app"
```

The startup/shutdown work lives in the `lifespan` handler in `app/main.py`: it loads and validates
the dataset on boot (so a broken data file fails fast instead of erroring on the first request) and
cleans up on the way out.

## Tests and checks

```bash
uv run pytest
uv run ruff check .
uv run mypy .
```

## Layout

```
app/
  main.py            routes + /api/analyze
  i18n.py            CZ/EN strings
  services/
    metrics.py       data loading and KPI/period math
    analyst.py       prompt + Gemini call + demo fallback
  templates/         base, dashboard, clanek, analyst
  data/              the generated dataset
scripts/             dataset generator
tests/
```

## Deploy

Not deployed anywhere — it's meant to be run locally from this repo. There's a `Dockerfile` if you
want to ship it (e.g. `gcloud run deploy --source .`); just pass `GEMINI_API_KEY` for live analysis.
