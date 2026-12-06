# Flood-It! Game Analytics (BigQuery SQL · Python · dbt)

Product analytics on the public **Flood-It!** mobile puzzle game dataset: a Google Analytics 4 /
Firebase event export (114 days, obfuscated) queried in **BigQuery**. The project covers data
profiling, engagement KPIs, install-cohort retention, a level funnel and an iOS vs Android
comparison, with every reported number generated from the queries.

**Source table:** `firebase-public-project.analytics_153293282.events_*`
([dataset docs](https://developers.google.com/analytics/bigquery/app-gaming-demo-dataset))
**Stack:** BigQuery (Sandbox), Standard SQL, Python (pandas, SciPy, matplotlib), dbt Core (Week 2)

<!-- RESULTS:START -->
## Key findings (Week 1)

_Run `python python/run_week1.py --project <your-gcp-project-id>` to generate this section from the query results._
<!-- RESULTS:END -->

## Questions answered

| # | Question | Query |
|---|---|---|
| 1 | How big is the dataset and can the totals be trusted? | `01`, `03` |
| 2 | Which events exist, and how clean are the descriptive fields? | `04`–`09` |
| 3 | How many users are active daily / weekly / monthly, and how sticky is the game? | `10`, `11` |
| 4 | How many new users come back on Day 1, 7 and 14, by weekly cohort and platform? | `12` |
| 5 | Where do new users drop off between install, first level start and first level completion? | `13` |
| 6 | Do iOS and Android users retain and convert differently? | `python/week1_report.py` |

## Method highlights

- **Cost control:** only needed columns are selected, every query is dry-run first and the runner
  aborts if any query would scan more than a set limit.
- **Validation:** row counts are cross-checked against table metadata (`__TABLES__`).
- **Nested data:** `event_params` (ARRAY of STRUCT) is flattened with `UNNEST`.
- **WAU / MAU:** computed as distinct users over trailing 7 / 28-day windows with a date join,
  because BigQuery does not support `COUNT(DISTINCT) OVER (window frame)`.
- **Sessions:** rebuilt from timestamps with `LAG` and a 30-minute inactivity rule, cross-checked
  against the SDK's `session_start` event.
- **Retention:** Day N retention uses only users whose install date is at least N days before the
  last date in the data (no right-censoring bias).
- **Funnel:** ordered per user (each step at or after the previous one), first occurrence via `MIN`.
- **iOS vs Android:** two-proportion z-tests with 95% confidence intervals and a Bonferroni
  correction, plus a note on why an observational platform comparison is not an experiment.

Metric definitions: [docs/metric_definitions.md](docs/metric_definitions.md) ·
Data limitations: [docs/data_notes.md](docs/data_notes.md)

## Repository structure

```
sql/        numbered queries, each runnable on its own in the BigQuery console
python/     run_week1.py (runs all queries) · week1_report.py (charts, z-tests, report)
results/    query outputs as CSV (generated)
docs/       data_notes.md · metric_definitions.md · week1_results.md (generated) · img/
dbt/        dbt project (Week 2)
```

## Reproduce

Requires a Google Cloud project with BigQuery (the free Sandbox is enough).

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows Git Bash  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python python/run_week1.py --project <your-gcp-project-id> --dry-run-only   # free: syntax + bytes check
python python/run_week1.py --project <your-gcp-project-id>                  # run, save CSVs, build report
```

## Roadmap

- [x] Week 1: profiling, data quality, engagement, retention, funnel, platform comparison
- [ ] dbt models: `stg_events` → `int_user_days` → `fct_retention`, `fct_funnel`, `dim_users`, with tests and documented metrics
- [ ] Anomaly detection on daily event volume
- [ ] LLM-written KPI summary with a code-level guardrail that checks every number against the source table
