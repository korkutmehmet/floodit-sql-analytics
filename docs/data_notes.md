# Data notes

Facts, limitations and open questions about the source data. Generated profile tables are in
[week1_results.md](week1_results.md).

## Source
- Table: `firebase-public-project.analytics_153293282.events_*`, one sharded table per day.
- Google describes the data as obfuscated to look like a real GA4 implementation; some fields hold
  placeholders (`<Other>`, `NULL`, `''`), and internal consistency may be limited.

## Validated facts (Day 1)
- 5,700,000 events, 15,175 users, 114 days (2018-06-12 to 2018-10-03).
- Row count confirmed against table metadata: 114 tables, 5,700,000 rows, about 3,959 MB.
- No events have a NULL `user_pseudo_id`.

## Structure
- One row per event. `event_timestamp` is INT64 microseconds since epoch (UTC);
  `event_date` is a `'YYYYMMDD'` STRING in the app's reporting timezone.
- `geo`, `device`, `app_info` are STRUCTs (dot notation). `event_params` is an ARRAY of STRUCTs
  and needs `UNNEST`.
- Each parameter fills exactly one of `value.string_value / int_value / float_value / double_value`;
  reading the wrong field returns NULL without an error.

## Observations
- Level events carry a `_quickplay` suffix (e.g. `level_complete_quickplay`), so queries match them
  with `LIKE 'level_start%'` / `LIKE 'level_complete%'`.
- `level_complete_quickplay` has parameters `value` (int) and `board` (string, e.g. `S`).
- 5,700,000 / 114 = exactly 50,000 events per day on average, suggesting a fixed-size sample.
  Tested in `05_daily_volume.sql` (result in week1_results.md).

## Limitations
- Obfuscated public sample: use ratios (retention, conversion, stickiness), not absolute volumes,
  as findings.
- Meaning of `value` and `board` is undocumented; they are not interpreted.
- Users who installed before 2018-06-12 have no `first_open` and are excluded from cohorts and
  the funnel.
- Late cohorts have fewer eligible users for D7 / D14; retention counts only eligible users.
- `user_pseudo_id` is per app install: a reinstall or second device looks like a new user.

## Open questions
- Are placeholder rates concentrated in particular countries or app versions?
- Does the share of `<Other>` values change over time (a tracking change)?
