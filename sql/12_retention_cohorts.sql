-- 12_retention_cohorts.sql  (Day 4)
-- Weekly install cohorts (first_open) and classic Day 1 / 7 / 14 retention by platform.
--
-- Definitions (also in docs/metric_definitions.md):
--   install_date   = date of the user's first first_open event (MIN handles reinstalls)
--   Dn retained    = user has ANY event exactly n days after install_date
--   Dn eligible    = install_date + n <= last date in the data   (date-boundary rule)
--   Dn retention   = retained / eligible   -- NOT retained / cohort size
-- Users without first_open (installed before 2018-06-12) are excluded from cohorts.
WITH events AS (
  SELECT
    user_pseudo_id,
    platform,
    event_name,
    PARSE_DATE('%Y%m%d', event_date) AS activity_date
  FROM `firebase-public-project.analytics_153293282.events_*`
),
bounds AS (
  SELECT MAX(activity_date) AS last_date FROM events            -- computed, not hardcoded
),
installs AS (
  SELECT
    user_pseudo_id,
    ANY_VALUE(platform)  AS platform,
    MIN(activity_date)   AS install_date
  FROM events
  WHERE event_name = 'first_open'
  GROUP BY user_pseudo_id
),
activity AS (
  SELECT DISTINCT user_pseudo_id, activity_date FROM events
),
user_flags AS (
  SELECT
    i.user_pseudo_id,
    i.platform,
    i.install_date,
    DATE_TRUNC(i.install_date, WEEK(MONDAY))                                    AS cohort_week,
    LOGICAL_OR(a.activity_date = DATE_ADD(i.install_date, INTERVAL 1 DAY))      AS d1_retained,
    LOGICAL_OR(a.activity_date = DATE_ADD(i.install_date, INTERVAL 7 DAY))      AS d7_retained,
    LOGICAL_OR(a.activity_date = DATE_ADD(i.install_date, INTERVAL 14 DAY))     AS d14_retained
  FROM installs i
  JOIN activity a USING (user_pseudo_id)           -- every installer has >= 1 activity row (install day)
  GROUP BY i.user_pseudo_id, i.platform, i.install_date, cohort_week
)
SELECT
  u.cohort_week,
  u.platform,
  COUNT(*)                                                                  AS cohort_users,
  COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 1 DAY))          AS d1_eligible,
  COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 1 DAY)  AND u.d1_retained)  AS d1_retained,
  COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 7 DAY))          AS d7_eligible,
  COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 7 DAY)  AND u.d7_retained)  AS d7_retained,
  COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 14 DAY))         AS d14_eligible,
  COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 14 DAY) AND u.d14_retained) AS d14_retained,
  ROUND(SAFE_DIVIDE(
    COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 1 DAY) AND u.d1_retained),
    COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 1 DAY))), 4)   AS d1_retention,
  ROUND(SAFE_DIVIDE(
    COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 7 DAY) AND u.d7_retained),
    COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 7 DAY))), 4)   AS d7_retention,
  ROUND(SAFE_DIVIDE(
    COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 14 DAY) AND u.d14_retained),
    COUNTIF(u.install_date <= DATE_SUB(b.last_date, INTERVAL 14 DAY))), 4)  AS d14_retention   -- NULL = no eligible users yet
FROM user_flags u
CROSS JOIN bounds b
GROUP BY u.cohort_week, u.platform
ORDER BY u.cohort_week, u.platform;
