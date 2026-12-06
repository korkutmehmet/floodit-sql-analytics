"""
week1_report.py - turn results/*.csv into charts, statistics and markdown.

Every number written to docs/week1_results.md and README.md is computed here from
the query results. Nothing is typed in by hand, so re-running the queries
re-writes the findings.

Day 6 lives here too: two-proportion z-tests comparing iOS vs Android.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no GUI needed, just write PNGs
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import norm

README_START = "<!-- RESULTS:START -->"
README_END = "<!-- RESULTS:END -->"
COLORS = {"ANDROID": "#2a9d8f", "IOS": "#e76f51", "ALL": "#264653"}


# --------------------------------------------------------------------------- stats
def two_proportion_ztest(x1: int, n1: int, x2: int, n2: int) -> dict:
    """Pooled two-proportion z-test (H0: p1 == p2) plus a 95% CI for p1 - p2.

    pooled p is used for the test statistic (assumes H0 true);
    the unpooled SE is used for the confidence interval.
    """
    p1, p2 = x1 / n1, x2 / n2
    p_pool = (x1 + x2) / (n1 + n2)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se_pool if se_pool > 0 else float("nan")
    p_value = 2 * (1 - norm.cdf(abs(z)))
    se_diff = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    diff = p1 - p2
    return {
        "p1": p1, "n1": n1, "p2": p2, "n2": n2, "diff": diff,
        "ci_low": diff - 1.96 * se_diff, "ci_high": diff + 1.96 * se_diff,
        "z": z, "p_value": p_value,
    }


# --------------------------------------------------------------------------- helpers
def _read(results: Path, stem: str) -> pd.DataFrame | None:
    f = results / f"{stem}.csv"
    return pd.read_csv(f) if f.exists() else None


def _pct(x: float, digits: int = 1) -> str:
    return "n/a" if pd.isna(x) else f"{100 * x:.{digits}f}%"


def _int(x) -> str:
    return f"{int(x):,}"


def _md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False)


def _pooled_retention(ret: pd.DataFrame) -> pd.DataFrame:
    """Sum retained / eligible across all cohort weeks, per platform and overall."""
    cols = [f"d{n}_{k}" for n in (1, 7, 14) for k in ("eligible", "retained")]
    by_p = ret.groupby("platform")[cols + ["cohort_users"]].sum()
    by_p.loc["ALL"] = by_p.sum()
    for n in (1, 7, 14):
        by_p[f"d{n}_retention"] = by_p[f"d{n}_retained"] / by_p[f"d{n}_eligible"].where(by_p[f"d{n}_eligible"] > 0)
    return by_p.reset_index()


# --------------------------------------------------------------------------- charts
def _chart_dau(dau: pd.DataFrame, out: Path) -> None:
    d = dau.copy()
    d["activity_date"] = pd.to_datetime(d["activity_date"])
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(d["activity_date"], d["dau"], color="#9bb7c4", lw=1, label="DAU")
    ax.plot(d["activity_date"], d["dau_7d_avg"], color=COLORS["ALL"], lw=2.2, label="DAU, 7-day average")
    ax.set_title("Daily active users")
    ax.set_ylabel("users")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def _chart_retention(pooled: pd.DataFrame, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    days = [1, 7, 14]
    for _, r in pooled.iterrows():
        vals = [100 * r[f"d{n}_retention"] for n in days]
        ax.plot(days, vals, marker="o", lw=2, color=COLORS.get(r["platform"], "#888"), label=r["platform"])
        ax.annotate(f"{vals[-1]:.1f}%", (days[-1], vals[-1]), textcoords="offset points", xytext=(6, 0), va="center", fontsize=9)
    ax.set_xticks(days, [f"Day {n}" for n in days])
    ax.set_ylabel("% of eligible users active")
    ax.set_title("Retention after install, all weekly cohorts pooled")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def _chart_funnel(funnel: pd.DataFrame, out: Path) -> None:
    steps = ["step1_first_open", "step2_level_start", "step3_level_complete"]
    labels = ["first_open", "level start", "level complete"]
    f = funnel[funnel["platform"] != "ALL"]
    fig, ax = plt.subplots(figsize=(7, 4))
    width = 0.8 / max(len(f), 1)
    for i, (_, r) in enumerate(f.iterrows()):
        vals = [100 * r[s] / r["step1_first_open"] for s in steps]
        xs = [k + i * width for k in range(len(steps))]
        bars = ax.bar(xs, vals, width, color=COLORS.get(r["platform"], "#888"), label=r["platform"])
        ax.bar_label(bars, fmt="%.0f%%", fontsize=8, padding=2)
    ax.set_xticks([k + width * (len(f) - 1) / 2 for k in range(len(steps))], labels)
    ax.set_ylabel("% of new users")
    ax.set_title("Level funnel for new users (ordered steps)")
    ax.set_ylim(0, 110)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- report
def build_report(repo: Path) -> None:
    results = repo / "results"
    img = repo / "docs" / "img"
    img.mkdir(parents=True, exist_ok=True)

    ov = _read(results, "01_dataset_overview")
    val = _read(results, "03_validate_row_counts")
    inv = _read(results, "04_event_inventory")
    daily = _read(results, "05_daily_volume")
    fq = _read(results, "06_field_quality")
    plat = _read(results, "07_users_by_platform")
    ctry = _read(results, "08_users_by_country")
    params = _read(results, "09_event_params_inventory")
    dau = _read(results, "10_dau_wau_mau")
    sess = _read(results, "11_sessions_per_user")
    ret = _read(results, "12_retention_cohorts")
    fun = _read(results, "13_level_funnel")

    md: list[str] = ["# Week 1 results (auto-generated)",
                     "",
                     "Generated by `python/week1_report.py` from `results/*.csv`. Do not edit by hand: re-run the script.",
                     ""]
    bullets: list[str] = []

    # ---- Day 1-2: dataset & quality
    md += ["## Day 1-2: dataset profile and data quality", ""]
    if ov is not None:
        o = ov.iloc[0]
        md.append(f"- **{_int(o.total_events)} events**, **{_int(o.total_users)} users**, "
                  f"**{_int(o.total_days)} days** ({o.first_day} to {o.last_day}).")
        md.append(f"- Events with a NULL `user_pseudo_id`: {_int(o.total_events - o.events_with_user_id)}.")
        bullets.append(f"{_int(o.total_events)} events from {_int(o.total_users)} users over {_int(o.total_days)} days.")
        if val is not None:
            v = val.iloc[0]
            match = "matches" if int(v.total_rows) == int(o.total_events) else "DOES NOT match"
            md.append(f"- Validation: table metadata shows {_int(v.n_tables)} daily tables and "
                      f"{_int(v.total_rows)} rows, which {match} `COUNT(*)`. Storage: {v.total_mb:,.0f} MB.")
    if daily is not None:
        lo, hi, mean = daily.events.min(), daily.events.max(), daily.events.mean()
        if lo == hi:
            verdict = f"every day has exactly {_int(lo)} events, so the public dataset is a **fixed-size daily sample**, not full traffic. Absolute volumes are not meaningful; ratios are."
        else:
            verdict = f"daily events range from {_int(lo)} to {_int(hi)} (mean {mean:,.0f}), so volume is not fixed per day."
        md.append(f"- Daily volume: {verdict}")
        md.append(f"- Daily users range from {_int(daily.users.min())} to {_int(daily.users.max())}.")
    md.append("")
    if inv is not None:
        md += ["### Top 15 events", "", _md(inv.head(15)), ""]
        lvl = inv[inv.event_name.str.startswith("level_")]
        if len(lvl):
            md.append("Level events found: " + ", ".join(f"`{e}`" for e in lvl.event_name) + ".")
            md.append("")
    if fq is not None:
        md += ["### Missing and placeholder values", "", _md(fq), ""]
    if plat is not None:
        md += ["### Users by platform", "", _md(plat), ""]
        if ov is not None:
            s = int(plat.users.sum())
            note = "equals" if s == int(ov.iloc[0].total_users) else f"differs from ({s - int(ov.iloc[0].total_users):+,})"
            md.append(f"Sum of platform users ({_int(s)}) {note} total users, so each user belongs to one platform.")
            md.append("")
        bullets.append("Platform split: " + ", ".join(f"{r.platform} {_int(r.users)} users ({r.pct_users:.1f}%)" for r in plat.itertuples()) + ".")
    if ctry is not None:
        md += ["### Top 10 countries by users", "", _md(ctry.head(10)), ""]
    if params is not None:
        md += [f"### Event parameters (UNNEST)", "",
               f"{params.param_key.nunique()} distinct parameter keys across {params.event_name.nunique()} event types. "
               "Level-event parameters and the `value.*` field each one uses:", ""]
        lv = params[params.event_name.str.startswith("level_")]
        md += [_md(lv if len(lv) else params.head(20)), ""]

    # ---- Day 3: engagement
    if dau is not None:
        _chart_dau(dau, img / "dau_trend.png")
        full = dau[dau.full_mau_window.astype(str).str.lower() == "true"]
        md += ["## Day 3: engagement", "",
               f"- Average DAU: {dau.dau.mean():,.0f} (min {_int(dau.dau.min())}, max {_int(dau.dau.max())}).",
               f"- Average DAU/MAU (stickiness) on {len(full)} days with a complete 28-day window: {_pct(full.dau_mau.mean())}."
               if len(full) else "- No day has a full 28-day MAU window.",
               f"- Last day: WAU {_int(dau.wau.iloc[-1])}, MAU {_int(dau.mau.iloc[-1])}.",
               "", "![DAU](img/dau_trend.png)", ""]
        bullets.append(f"Average DAU {dau.dau.mean():,.0f}; average DAU/MAU stickiness {_pct(full.dau_mau.mean())} (days with a full 28-day window).")
    if sess is not None:
        md += ["### Sessions per user (30-minute inactivity rule)", "", _md(sess), ""]
        a = sess[sess.platform == "ALL"]
        if len(a):
            a = a.iloc[0]
            md.append(f"Rebuilt sessions: {_int(a.sessions_30min_rule)} vs SDK `session_start` events: {_int(a.session_start_events)}.")
            md.append("")

    # ---- Day 4: retention
    pooled = None
    if ret is not None:
        pooled = _pooled_retention(ret)
        _chart_retention(pooled, img / "retention_by_platform.png")
        show = pooled[["platform", "cohort_users", "d1_eligible", "d1_retention", "d7_eligible", "d7_retention", "d14_eligible", "d14_retention"]].copy()
        for n in (1, 7, 14):
            show[f"d{n}_retention"] = show[f"d{n}_retention"].map(_pct)
        weekly = ret.groupby("cohort_week")[["cohort_users", "d1_eligible", "d1_retained", "d7_eligible", "d7_retained", "d14_eligible", "d14_retained"]].sum().reset_index()
        for n in (1, 7, 14):
            weekly[f"D{n}"] = (weekly[f"d{n}_retained"] / weekly[f"d{n}_eligible"].where(weekly[f"d{n}_eligible"] > 0)).map(_pct)
        md += ["## Day 4: install cohorts and retention", "",
               "Retention = users active exactly N days after install / users whose install date is at least N days before the last date in the data.", "",
               _md(show), "", "![Retention](img/retention_by_platform.png)", "",
               "### By weekly cohort (all platforms)", "",
               _md(weekly[["cohort_week", "cohort_users", "D1", "D7", "D14"]]), ""]
        a = pooled[pooled.platform == "ALL"].iloc[0]
        bullets.append(f"{_int(a.cohort_users)} new users in weekly install cohorts; pooled retention D1 {_pct(a.d1_retention)}, D7 {_pct(a.d7_retention)}, D14 {_pct(a.d14_retention)}.")

    # ---- Day 5: funnel
    if fun is not None:
        _chart_funnel(fun, img / "funnel_by_platform.png")
        show = fun.copy()
        for c in [c for c in show.columns if c.startswith(("conv_", "dropoff_"))]:
            show[c] = show[c].map(_pct)
        md += ["## Day 5: level funnel", "",
               "Ordered funnel per new user: `first_open` then first `level_start*` then first `level_complete*`, each at or after the previous step.", "",
               _md(show), "", "![Funnel](img/funnel_by_platform.png)", ""]
        a = fun[fun.platform == "ALL"].iloc[0]
        bullets.append(f"Level funnel: {_pct(a.conv_open_to_start)} of new users start a level and {_pct(a.conv_open_to_complete)} complete one; "
                       f"the biggest drop is {'install to first level' if a.dropoff_step1_to_2 >= a.dropoff_step2_to_3 else 'first level start to completion'}.")

    # ---- Day 6: iOS vs Android
    tests = []
    if pooled is not None and {"IOS", "ANDROID"} <= set(pooled.platform):
        i, an = pooled.set_index("platform").loc["IOS"], pooled.set_index("platform").loc["ANDROID"]
        for n in (1, 7):
            if i[f"d{n}_eligible"] > 0 and an[f"d{n}_eligible"] > 0:
                tests.append((f"D{n} retention", two_proportion_ztest(int(i[f"d{n}_retained"]), int(i[f"d{n}_eligible"]),
                                                                   int(an[f"d{n}_retained"]), int(an[f"d{n}_eligible"]))))
    if fun is not None and {"IOS", "ANDROID"} <= set(fun.platform):
        i, an = fun.set_index("platform").loc["IOS"], fun.set_index("platform").loc["ANDROID"]
        tests.append(("Install to level complete", two_proportion_ztest(int(i.step3_level_complete), int(i.step1_first_open),
                                                                       int(an.step3_level_complete), int(an.step1_first_open))))
    if tests:
        alpha = 0.05 / len(tests)  # Bonferroni: several tests on the same users
        rows = []
        for name, t in tests:
            rows.append({"metric": name, "iOS": f"{_pct(t['p1'])} (n={_int(t['n1'])})", "Android": f"{_pct(t['p2'])} (n={_int(t['n2'])})",
                         "diff (pp)": f"{100 * t['diff']:+.1f}", "95% CI (pp)": f"[{100 * t['ci_low']:+.1f}, {100 * t['ci_high']:+.1f}]",
                         "z": f"{t['z']:.2f}", "p-value": f"{t['p_value']:.4f}", f"significant at {alpha:.4f}": "yes" if t["p_value"] < alpha else "no"})
        md += ["## Day 6: iOS vs Android", "",
               "Two-proportion z-test (pooled SE for z, unpooled SE for the CI). "
               f"With {len(tests)} tests the Bonferroni-adjusted threshold is {alpha:.4f}.", "",
               _md(pd.DataFrame(rows)), "",
               "**Why this is not an experiment:** users were not randomly assigned to a platform. iOS and Android users differ in "
               "country mix, device price, acquisition channel and app version, so a significant difference shows that the platforms "
               "differ, not that the platform causes it. A causal claim would need a randomized test inside one platform, or at least "
               "a comparison controlled for country and install week.", ""]
        sig = [n for (n, t) in tests if t["p_value"] < alpha]
        bullets.append("iOS vs Android (z-test, Bonferroni): " + (f"significant difference in {', '.join(sig)}." if sig else "no significant difference."))

    (repo / "docs" / "week1_results.md").write_text("\n".join(md), encoding="utf-8")

    # ---- README section
    readme = repo / "README.md"
    block = [README_START, "## Key findings (Week 1)", "",
             "_Auto-generated from query results by `python/week1_report.py`. Full tables: [docs/week1_results.md](docs/week1_results.md)._", ""]
    block += [f"- {b}" for b in bullets]
    for name, title in [("dau_trend.png", "DAU"), ("retention_by_platform.png", "Retention"), ("funnel_by_platform.png", "Funnel")]:
        if (img / name).exists():
            block += ["", f"![{title}](docs/img/{name})"]
    block.append(README_END)
    text = readme.read_text(encoding="utf-8") if readme.exists() else ""
    new = "\n".join(block)
    if README_START in text and README_END in text:
        text = re.sub(re.escape(README_START) + r".*?" + re.escape(README_END), lambda _: new, text, flags=re.S)
    else:
        text = text.rstrip() + "\n\n" + new + "\n"
    readme.write_text(text, encoding="utf-8")
