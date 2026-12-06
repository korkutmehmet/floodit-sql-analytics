"""
run_week1.py - run all Week 1 SQL against BigQuery, save results, build the report.

Usage (from the repo root, in Git Bash):
    python python/run_week1.py --project YOUR_GCP_PROJECT_ID
    python python/run_week1.py --project YOUR_GCP_PROJECT_ID --dry-run-only
    python python/run_week1.py --report-only          # rebuild report from saved CSVs

What it does:
  1. Dry-runs every sql/*.sql file first (free): catches SQL errors and prints the
     bytes each query WILL scan. Stops if any query fails or exceeds --max-gb.
  2. Runs each query and saves the result to results/<file>.csv
  3. Calls week1_report.build_report(): charts, z-tests, docs/week1_results.md,
     and the auto-generated findings section of README.md.

Auth: the first run opens a browser window for Google sign-in (pydata-google-auth).
The token is cached in your user profile, never inside the repo.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SQL_DIR = REPO / "sql"
RESULTS_DIR = REPO / "results"

# 02 returns nested ARRAY/STRUCT rows meant for eyeballing in the console, not a CSV.
SKIP = {"02_schema_peek.sql"}

SCOPES = ["https://www.googleapis.com/auth/bigquery"]


def get_client(project: str):
    import pydata_google_auth
    from google.cloud import bigquery

    creds = pydata_google_auth.get_user_credentials(SCOPES, use_local_webserver=True)
    return bigquery.Client(project=project, credentials=creds)


def sql_files() -> list[Path]:
    return [p for p in sorted(SQL_DIR.glob("*.sql")) if p.name not in SKIP]


def dry_run_all(client, files: list[Path], max_gb: float) -> bool:
    from google.cloud import bigquery

    cfg = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
    ok, total = True, 0
    print(f"\n{'file':<34}{'GB to scan':>12}")
    print("-" * 46)
    for f in files:
        try:
            job = client.query(f.read_text(encoding="utf-8"), job_config=cfg)
            gb = job.total_bytes_processed / 1024**3
            total += gb
            flag = "  <-- over limit" if gb > max_gb else ""
            ok &= gb <= max_gb
            print(f"{f.name:<34}{gb:>12.3f}{flag}")
        except Exception as e:  # SQL error: show it, keep checking the others
            ok = False
            print(f"{f.name:<34}{'ERROR':>12}\n    {str(e).splitlines()[0][:300]}")
    print("-" * 46)
    print(f"{'TOTAL':<34}{total:>12.3f}   (Sandbox free tier: 1,024 GB/month)\n")
    return ok


def run_all(client, files: list[Path]) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    for f in files:
        print(f"running {f.name} ...", end=" ", flush=True)
        df = client.query(f.read_text(encoding="utf-8")).to_dataframe()
        out = RESULTS_DIR / f"{f.stem}.csv"
        df.to_csv(out, index=False)
        print(f"{len(df)} rows -> results/{out.name}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", help="Your GCP project ID (console top bar, e.g. floodit-analytics-123456)")
    ap.add_argument("--max-gb", type=float, default=5.0, help="Abort if any single query would scan more than this")
    ap.add_argument("--dry-run-only", action="store_true")
    ap.add_argument("--report-only", action="store_true", help="Skip BigQuery, rebuild report from results/*.csv")
    args = ap.parse_args()

    if not args.report_only:
        if not args.project:
            ap.error("--project is required unless --report-only")
        client = get_client(args.project)
        files = sql_files()
        if not dry_run_all(client, files, args.max_gb):
            print("Stopped: fix the errors / limits above before running.")
            return 1
        if args.dry_run_only:
            return 0
        run_all(client, files)

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from week1_report import build_report

    build_report(REPO)
    print("\nDone: results/, docs/img/, docs/week1_results.md, README.md updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
