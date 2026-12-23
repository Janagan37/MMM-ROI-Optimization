# Solution architecture

```mermaid
flowchart LR
  subgraph Sources
    I[Internal: CRM, policy admin, finance, ad platforms]
    P[Public: competitor sites, search trends, reviews]
    S[Synthetic generator]
  end
  Sources --> C[Cleaning rules] --> DB[(PostgreSQL schema mi)]
  DB --> M[MMM: adstock + saturation + controls]
  M --> V[Validation: holdout, bootstrap, experiments]
  M --> DB
  DB --> A[FastAPI: ROI, scores, optimizer]
  A --> R[React dashboard]
```

In this build only the synthetic generator and a hand-collected competitor file feed the pipeline.

## Components
| Path | Responsibility |
|---|---|
| `backend/app/synth` | Ground truth, product catalogue, data generator |
| `backend/app/etl` | Cleaning rules |
| `backend/app/model` | Adstock, saturation, panel, fit, validation |
| `backend/app/analytics` | Filtered queries, ROI, scoring, optimizer, sentiment |
| `backend/app/api` | HTTP endpoints |
| `backend/app/pipeline.py` | generate, load, train |
| `backend/sql/schema.sql` | Database schema |
| `frontend/src` | React dashboard (Vite, React Router, Recharts) |

## Database
Dimensions: `dim_region`, `dim_channel`, `dim_product`, `dim_campaign`.
Weekly facts: `fact_marketing_weekly` (week, region, campaign), `fact_sales_weekly`
(week, region, product), `fact_external_weekly` (week, region).
Reference: `competitor_fact`, `social_post`, `keyword_interest`.
Model outputs: `model_run`, `fact_contribution`, `fact_decomposition`.
Ground truth sits apart in `synthetic_truth` so it cannot leak into modelling.
Every fact has a `data_class` column (`synthetic`, `public`, `internal`).

`load` drops and recreates these schemas. Before real data, replace it with migrations.

## API
`GET /api/{meta,overview,sales,products,channels,roi,competitors,external,trends,model,recommendations}`,
`POST /api/optimize`. Interactive documentation at `/docs` when the API is running.
Filters: `start`, `end`, `region`, `product`, `channel`, `campaign`. Sales have no channel or
campaign dimension, so those filters apply only to marketing and contribution figures.

## Technology choices
- **Own MMM (SciPy) instead of Meridian or Robyn.** Small, inspectable and runs in seconds.
  Meridian (Bayesian, geo-level) is the natural upgrade when real data arrives.
- **Difference-in-differences instead of DoWhy/EconML** for holdout read-outs.
- **scikit-learn** only as a predictive benchmark.
- **Cron instead of Airflow** until there is more than one data source to orchestrate.
