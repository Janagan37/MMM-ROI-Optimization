# Real-Data Readiness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Load Star Health's own CSV files, check them, train on them and label results honestly, with profit margin per product, plus a short demo walkthrough.

**Architecture:** A new reader turns a folder of CSV files into the tables the pipeline already uses and lists every problem before anything is loaded. Training stops depending on the synthetic ground truth. The synthetic demo keeps working unchanged.

**Tech Stack:** Python 3.11, pandas, FastAPI, PostgreSQL, React 19, pytest.

**Spec:** `docs/research/11-project-plan.md` (phase 4 preparation, data checks, policy profitability)

## Global Constraints

- Money: spend in INR lakh; premium and commission in INR, excluding GST.
- Sales commission is never part of media spend.
- `data_class` is `synthetic`, `public` or `internal`; loaded company files are `internal`.
- Company data is never committed: `data/internal/` goes in `.gitignore`.
- Anything not available is left empty, never estimated.
- Commits are authored by the repository user, with no Claude co-author line. Push only when asked.
- Tests run against the local database. No test may drop or reload it.

Out of scope: renewal (churn) data from company files, website traffic, news flags, competitor timeline, sign-in.

## Review Focus

- Dates written day-first (`05-01-2026`): rejected with the file and row, not silently read as 1 May. Task 1.
- A region or week missing from sales or external data: named in the problem list, not a crash in training. Task 1.
- Spend typed in rupees: flagged, not passed into the model. Task 1.
- Fewer than 104 weeks: refused with the number found. Task 1.
- No social posts or keyword file: Trends and Products pages still load. Task 2.

## Input files

One folder, one CSV each.

| File | Columns | Required |
|---|---|---|
| `regions.csv` | region_id, name | yes |
| `channels.csv` | channel_id, name | yes |
| `products.csv` | product_id, name, segment, status, note, margin | yes (margin may be blank) |
| `marketing_weekly.csv` | week_start, region_id, campaign_id, channel_id, product_id, spend_lakh, impressions, clicks, reach, leads, applications, attributed_policies | yes (counts may be blank) |
| `sales_weekly.csv` | week_start, region_id, product_id, policies_issued, premium, commission | yes |
| `external_weekly.csv` | week_start, region_id, tax_season, fy_end, festival, price_index, competitor_index, search_interest | yes |
| `experiments.csv` | id, channel_id, region_id, start, weeks | no |

`week_start` is a Monday written `YYYY-MM-DD`.

---

### Task 1: Read and check a data folder

**Files:**
- Create: `backend/app/etl/files.py`, `backend/tests/test_files.py`
- Modify: `backend/app/pipeline.py` (add `check` and `templates` steps), `.gitignore`

**Interfaces:**
- Consumes: `clean.ALIASES`, `clean.KEY`, `clean.RUPEE_THRESHOLD`.
- Produces: `TEMPLATES: dict[str, list[str]]` (file stem to required columns); `read_inputs(folder: Path) -> tuple[dict[str, pd.DataFrame], list[str]]` (frames keyed by file stem, `week_start` parsed; an empty problem list means loadable); `write_templates(folder: Path) -> None`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.fixture()
def folder(tmp_path):
    """A small valid folder: 2 regions, 2 channels, 2 products, 104 Mondays."""

def test_valid_folder_has_no_problems(folder):
    frames, problems = read_inputs(folder)
    assert problems == []
    assert frames["sales_weekly"].week_start.dt.dayofweek.eq(0).all()

@pytest.mark.parametrize("break_it, expected", [
    (delete_file("sales_weekly"), "sales_weekly.csv is missing"),
    (drop_column("marketing_weekly", "spend_lakh"), "marketing_weekly.csv: missing column spend_lakh"),
    (set_value("sales_weekly", 0, "week_start", "05-01-2026"), "sales_weekly.csv row 2: week_start"),
    (set_value("sales_weekly", 0, "week_start", "2026-01-06"), "not a Monday"),
    (set_value("marketing_weekly", 0, "region_id", "ZZ"), "unknown region_id ZZ"),
    (set_value("marketing_weekly", 0, "spend_lakh", -1), "negative spend_lakh"),
    (set_value("marketing_weekly", 0, "spend_lakh", 250000), "looks like rupees"),
    (keep_weeks(80), "needs at least 104 weeks, found 80"),
    (delete_region_week("external_weekly"), "external_weekly.csv: no row for"),
])
def test_each_problem_is_named(folder, break_it, expected):
    break_it(folder)
    assert any(expected in p for p in read_inputs(folder)[1])
```

Row numbers are spreadsheet rows (the header is row 1). Write the five small break helpers in the test file.

- [ ] **Step 2:** Run `cd backend && .venv/bin/pytest tests/test_files.py -q`. Expected: FAIL, no module `app.etl.files`.
- [ ] **Step 3:** Implement the three names. Parse dates with `format="%Y-%m-%d", errors="coerce"`. Collect all problems; never stop at the first. Normalise channel aliases with `ALIASES` before checking ids.
- [ ] **Step 4:** Run the same command. Expected: PASS.
- [ ] **Step 5:** Add `python -m app.pipeline check FOLDER` (prints problems, exit code 1 if any) and `python -m app.pipeline templates FOLDER`. Add `data/internal/` to `.gitignore`.
- [ ] **Step 6:** Commit: `Check company data files before loading`.

### Task 2: Load the folder

**Files:**
- Modify: `backend/app/pipeline.py`, `backend/sql/schema.sql`
- Test: `backend/tests/test_files.py`

**Interfaces:**
- Consumes: `read_inputs`.
- Produces: `to_tables(frames: dict) -> dict[str, pd.DataFrame]` in `files.py`, keyed `mi.<table>`, fact frames with `data_class="internal"`; `load_folder(folder: Path, replace: bool)` in `pipeline.py`; nullable column `mi.dim_product.margin double precision`; table `mi.experiment(id text, channel_id text, region_id text, start date, weeks int)`.

- [ ] **Step 1: Write the failing tests**

```python
def test_tables_are_labelled_internal_and_complete(folder):
    t = to_tables(read_inputs(folder)[0])
    s = t["mi.fact_sales_weekly"]
    assert set(s.data_class) == {"internal"}
    assert s.avg_premium.iloc[0] == pytest.approx(s.premium.iloc[0] / s.policies_issued.iloc[0])
    assert list(t["mi.dim_campaign"].columns) == ["campaign_id", "channel_id", "product_id", "quarter"]

def test_keyword_and_post_readers_accept_empty_tables(monkeypatch):
    # replace market.query with a stub returning an empty frame with the right columns
    assert market.keywords()[1] == {}
    assert market.posts().empty
```

- [ ] **Step 2:** Run the tests. Expected: FAIL on `to_tables`.
- [ ] **Step 3:** Implement. `quarter` comes from the campaign's first week. A week with zero policies gets `avg_premium` 0. External columns not supplied stay empty. `load_folder` refuses when `read_inputs` reports problems, and refuses without `--replace` because loading drops and recreates schema `mi`.
- [ ] **Step 4:** Run the whole suite. Expected: PASS.
- [ ] **Step 5:** End-to-end on a separate database, never the demo one. Build `data/internal/sample` by exporting the frames from `generate()`, then:

```bash
createdb -h "$PWD/.pgrun" -p 5433 -U mmm mmm_check
(export DATABASE_URL="host=$PWD/.pgrun port=5433 user=mmm dbname=mmm_check"; cd backend && .venv/bin/python -m app.pipeline load-folder ../data/internal/sample --replace)
```

Run from the project folder. Expected: `database loaded`.
- [ ] **Step 6:** Commit: `Load company data folders`.

### Task 3: Train without known answers

**Files:**
- Modify: `backend/app/model/validate.py`, `backend/app/pipeline.py`, `frontend/src/pages/Validation.jsx`
- Test: `backend/tests/test_recovery.py`

**Interfaces:**
- Consumes: `mi.experiment` from Task 2.
- Produces: `experiments(panel, model, planned: list[dict]) -> list[dict]` (planned keys `id, channel, region, start, weeks`); `recovery_rows(channels, estimated, boot: pd.DataFrame, truth: pd.Series | None) -> list[dict]` with `true` and `error` set to `None` when there is no truth; `stability_stops(weeks: int) -> list[int]`.

- [ ] **Step 1: Write the failing tests**

```python
def test_recovery_without_truth_keeps_estimates_and_ranges():
    rows = recovery_rows(["tv"], np.array([10.0]), pd.DataFrame({"tv": [8.0, 12.0]}), None)
    assert rows[0]["true"] is None and rows[0]["error"] is None
    assert rows[0]["ci_low"] < rows[0]["estimated"] < rows[0]["ci_high"]

@pytest.mark.parametrize("weeks, stops", [(104, [104]), (130, [104, 117, 130]), (156, [104, 117, 130, 143, 156])])
def test_stability_windows_never_exceed_the_data(weeks, stops):
    assert stability_stops(weeks) == stops
```

- [ ] **Step 2:** Run. Expected: FAIL, names not defined.
- [ ] **Step 3:** Implement. `train()` reads planned experiments from `mi.experiment` (the synthetic load fills it from `ground_truth.EXPERIMENTS`) and queries `synthetic_truth` only when it has rows. On the Validation page, drop the "True policies" and "Error" columns and the recovery note when `true` is null.
- [ ] **Step 4:** Run the suite and `npm run build`. Expected: PASS.
- [ ] **Step 5:** Train on `mmm_check`. Expected: a printed holdout MAPE and no error.
- [ ] **Step 6:** Commit: `Train on data that has no known ground truth`.

### Task 4: Label the data correctly

**Files:**
- Modify: `backend/app/api/routes.py` (`meta`, recommendations `caveat`), `frontend/src/App.jsx`, `frontend/src/pages/Landing.jsx`
- Test: `backend/tests/test_api.py`

**Interfaces:**
- Produces: `data_label(classes: set[str]) -> str` returning `"internal"` if present, else `"synthetic"`; `meta.data_class` uses it.

- [ ] **Step 1:** Test: `data_label({"internal"}) == "internal"`, `data_label({"synthetic"}) == "synthetic"`, and `GET /api/meta` still returns `"synthetic"` on the demo database.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. With `internal`, the banner reads "Company data. Estimates from a model; test before moving budget." Renewal, sentiment and search-interest notes stay "synthetic" while their data is.
- [ ] **Step 4:** Run tests and build; check the banner in the browser on both databases. Expected: PASS.
- [ ] **Step 5:** Commit: `Say which data the dashboard is showing`.

### Task 5: Margin by product

**Files:**
- Modify: `backend/app/analytics/roi.py`, `frontend/src/pages/Budget.jsx`
- Test: `backend/tests/test_core.py`

**Interfaces:**
- Consumes: `mi.dim_product.margin` from Task 2.
- Produces: `contribution_per_policy(avg_premium: pd.Series, commission_rate: pd.Series, margins: pd.Series, default: float) -> pd.Series`. `unit_economics` keeps its signature and output columns.

- [ ] **Step 1: Write the failing test**

```python
def test_a_product_with_its_own_margin_uses_it():
    prem = pd.Series({"A": 1000.0, "B": 1000.0})
    out = contribution_per_policy(prem, pd.Series({"A": .15, "B": .15}), pd.Series({"A": .25, "B": np.nan}), 0.38)
    assert out["A"] == pytest.approx(100) and out["B"] == pytest.approx(230)
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement as `avg_premium * (margins.fillna(default) - commission_rate)` and use it in `unit_economics`. The margin slider then applies only to products without their own margin; say so beside the slider on the Budget page.
- [ ] **Step 4:** Reload the demo database (`python -m app.pipeline load`, then `train`; from `backend/`), run the suite. Expected: PASS, demo figures unchanged.
- [ ] **Step 5:** Commit: `Value each product with its own margin when known`.

### Task 6: Instructions and demo walkthrough

**Files:**
- Create: `docs/12-demo-walkthrough.md`
- Modify: `docs/03-data.md`, `docs/06-guide.md`, `README.md`

- [ ] **Step 1:** In `03-data.md`, add the input-file table above and the `templates`, `check`, `load-folder --replace` and `train` commands.
- [ ] **Step 2:** Write the walkthrough, one page: the problem; Budget page (today against recommendation); Try your own plan; Retention test planner; what we need from Star Health. For each step: what to click, what to say, what not to claim.
- [ ] **Step 3:** Link both from the README and check every link opens a file that exists.
- [ ] **Step 4:** Commit: `Document real-data loading and the demo walkthrough`.
