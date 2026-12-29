# MMM-ROI-Optimization

## Full platform (React, FastAPI, PostgreSQL)

Marketing intelligence, ROI measurement and budget optimization. **All sales, spend and ROI
figures are synthetic**; only the competitor page holds public information.

Needs Python 3.11+, [uv](https://docs.astral.sh/uv/), Node 20+ and PostgreSQL server binaries
(`PG_BIN` if not in `/usr/lib/postgresql/18/bin`). No sudo: the database is private to this folder.

```bash
scripts/setup.sh   # once: dependencies, database, synthetic data, model, reports
scripts/dev.sh     # API on :8000, dashboard on http://localhost:5173
```

Tests (after setup): `cd backend && .venv/bin/pytest`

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
