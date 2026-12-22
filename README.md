# MMM-ROI-Optimization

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
