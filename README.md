# MMM-ROI-Optimization

## Full platform (React, FastAPI, PostgreSQL)

Marketing intelligence, ROI measurement and budget optimization. **All sales, spend and ROI
figures are synthetic**; only the competitor page holds public information.

Needs Python 3.11+, [uv](https://docs.astral.sh/uv/), Node 20+ and PostgreSQL server binaries
(`PG_BIN` if not in `/usr/lib/postgresql/18/bin`). No sudo: the database is private to this folder.

### First-time setup (run once)

```bash
scripts/setup.sh
```

This installs the backend and frontend dependencies, starts the database, creates the synthetic data,
trains the model and writes the reports.

To use your own PostgreSQL server instead of the private one, copy `.env.example` to `backend/.env`
and fill in the `DB_*` values before running setup. Do not commit that file.

### Run both together

```bash
scripts/dev.sh
```

Dashboard: http://localhost:5173. API: http://localhost:8000. Press Ctrl+C to stop both.

### Or run them separately

Run these from the project folder.

1. Database (skip if you use your own server):

```bash
scripts/db.sh start
```

2. Backend, in one terminal:

```bash
cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000
```

Check it at http://localhost:8000/health. API pages are listed at http://localhost:8000/docs.

3. Frontend, in a second terminal:

```bash
cd frontend && npm run dev
```

Open http://localhost:5173. The dashboard needs the backend running.

### Campaign planner

`/campaign` forecasts demand for one product (ridge regression on trend, season and calendar flags,
used only if it beats "same week last year" on the last 26 weeks), then suggests weeks, regions and a
channel split from the response curves.

The written summary is a stand-in (fixed wording, labelled "not AI") until AI is switched on. To switch it on: `uv pip install --python backend/.venv/bin/python anthropic`, sign in
(`ant auth login`, or set `ANTHROPIC_API_KEY`) and start the server with `AI_SUMMARY=1`. It sends the
plan's aggregated figures and your note to Anthropic and is billed to your account.

## Access, decisions and data checks

- `APP_USERS="name:role:key,..."` (roles `viewer`, `analyst`, `approver`, `admin`) switches access control on.
  Unset, everything is open and names are recorded as typed, not verified. It is a prototype scheme, not single sign-on.
- Decisions, reviews and experiments are kept in the `app` schema (`APP_SCHEMA`), append-only.

## Checking the app

With the API and dashboard running:

```bash
scripts/verify.sh
```

It runs the backend tests, builds the frontend and opens every page in Google Chrome at desktop and phone size,
in both themes. `ALL_SCENARIOS=1 pytest tests/test_scenarios.py` tries every filter value on every page (about
ten minutes). The latest code audit and plan are in [docs/audit](docs/audit/2026-12-30-audit.md).

### If something fails

| Problem | Fix |
|---|---|
| "Database unavailable" | `scripts/db.sh start` |
| "Run: python -m app.pipeline ..." | `cd backend && .venv/bin/python -m app.pipeline all` |
| Port 5173 or 8000 already in use | Stop the other copy of the dashboard or API first |

Tests (after setup, database running): `cd backend && .venv/bin/pytest`

Documents: [requirements](docs/01-business-requirements.md), [architecture](docs/02-architecture.md),
[data](docs/03-data.md), [model](docs/04-model.md), [deployment](docs/05-deployment.md),
reports in [docs/reports](docs/reports).

## Earlier static prototype

The browser-only prototype below (`index.html`, `js/`, `css/`) is unchanged.

Marketing mix modeling (MMM) and ROI optimization platform prototype for a health insurer.
It generates a synthetic 104-week dataset (fixed seed), fits a regression with adstock and
saturation in the browser, and shows channel contribution, ROMI, external factors, a budget
optimizer with what-if sliders, model monitoring, data needs, methods and a roadmap.

> All numbers are synthetic and illustrative. None of it is real company data.

## Run

No build step or dependencies. ES modules need an HTTP server (not `file://`):

```bash
npm start            # or: python3 -m http.server 8080
# open http://localhost:8080
```

## Layout

```
index.html            page shell and static content (Data, Method tabs)
css/styles.css        theme (light/dark) and components
js/model.js           synthetic data, adstock/saturation, regression fit
js/optimizer.js       greedy budget optimizer and scenario maths
js/state.js           UI state (persisted to localStorage), profit maths
js/format.js          number/date formatting, DOM helpers
js/charts.js          SVG line chart
js/panels/*.js        one renderer per tab
js/main.js            tabs, controls, boot
```

## Model

```
Sales(t) = β0 + Σ βi · Saturation(Adstock(Spend i, t)) + Σ γj · External factor j(t) + ε(t)
Adstock(t) = Spend(t) + decay × Adstock(t−1)
Saturation(x) = 1 − exp(−x / c)
ROMI = (incremental contribution profit − spend) / spend × 100
```

The model is fitted on the first 90 weeks and tested on the last 14. Channel coefficients are
constrained to be non-negative.

Start here: [how the platform works](docs/06-guide.md) (pages, data, analysis, diagrams).

Problem solving: [AS-IS to TO-BE gap](docs/research/07-as-is-to-be-gap.md), [issue tree](docs/research/08-issue-tree.md), [hypotheses](docs/research/09-hypotheses.md), [solution blueprint](docs/research/10-solution-blueprint.md), [project plan](docs/research/11-project-plan.md).
