# Deployment and maintenance

## This prototype
Local only. The API has **no authentication**; keep it on 127.0.0.1.

## Before real data
1. Managed PostgreSQL with password or IAM auth; set `DATABASE_URL`. Separate read-only API role.
2. Single sign-on in front of dashboard and API; HTTPS.
3. Replace the drop-and-recreate load with migrations and incremental loads.
4. Data protection review (DPDP Act): use aggregated data; no personal data in this platform.
5. Serve `frontend/dist` from a web server that proxies `/api` to uvicorn.

## Schedule (example cron)
```
# Mondays 06:00: reload and retrain once real extract jobs exist
0 6 * * 1 cd /srv/mi/backend && .venv/bin/python -m app.pipeline load && .venv/bin/python -m app.pipeline train && .venv/bin/python -m app.report
```

## Monitoring and upkeep
| Check | Trigger | Action |
|---|---|---|
| Weekly forecast error | MAPE above 10% for 4 weeks | Investigate data, then refit |
| Channel effect drift | change above 25% between refits | Review before re-budgeting |
| Data quality report | duplicates or unit errors rise | Fix at source |
| Experiments | one large or uncertain channel per quarter | Calibrate the model |
| Assumptions | each quarter, and on any tax or price change | Update and retrain |

## Roadmap
1. Real data pilot and finance assumptions. 2. Experiment calibration of priors.
3. Bayesian geo model (Meridian). 4. Flight-timing optimisation. 5. Authentication and orchestration.
