-- 10_dau_wau_mau.sql  (Day 3)
-- Daily active users, rolling 7-day WAU and 28-day MAU, stickiness (DAU/MAU),
-- and a 7-day moving average of DAU.
--
-- Why a join and not a window for WAU/MAU: BigQuery does not allow
-- COUNT(DISTINCT ...) OVER (... ROWS BETWEEN ...). Summing DAU over 7 days would
-- double-count users active on several days. So for every calendar date we join
-- all user-days in the trailing window and count distinct users.
WITH user_days AS (               -- one row per user per active day (dedup first = cheaper joins)
  SELECT DISTINCT
    user_pseudo_id,
    PARSE_DATE('%Y%m%d', event_date) AS activity_date
  FROM `firebase-public-project.analytics_153293282.events_*`
),
calendar AS (
  SELECT DISTINCT activity_date AS d FROM user_days
),
first_day AS (
  SELECT MIN(d) AS first_date FROM calendar
),
dau AS (
  SELECT activity_date AS d, COUNT(*) AS dau          -- COUNT(*) is safe: user_days is already distinct
  FROM user_days
  GROUP BY d
),
wau AS (
  SELECT c.d, COUNT(DISTINCT u.user_pseudo_id) AS wau
  FROM calendar c
  JOIN user_days u
    ON u.activity_date BETWEEN DATE_SUB(c.d, INTERVAL 6 DAY) AND c.d   -- 7 days incl. today
  GROUP BY c.d
),
mau AS (
  SELECT c.d, COUNT(DISTINCT u.user_pseudo_id) AS mau
  FROM calendar c
  JOIN user_days u
    ON u.activity_date BETWEEN DATE_SUB(c.d, INTERVAL 27 DAY) AND c.d  -- 28 days incl. today
  GROUP BY c.d
)
SELECT
  dau.d                                                         AS activity_date,
  dau.dau,
  ROUND(AVG(dau.dau) OVER (ORDER BY dau.d
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1)           AS dau_7d_avg,   -- assumes no missing dates (validated: 114/114)
  wau.wau,
  mau.mau,
  ROUND(SAFE_DIVIDE(dau.dau, mau.mau), 4)                       AS dau_mau,      -- stickiness
  dau.d >= DATE_ADD(f.first_date, INTERVAL 6 DAY)               AS full_wau_window,
  dau.d >= DATE_ADD(f.first_date, INTERVAL 27 DAY)              AS full_mau_window  -- early MAU is understated
FROM dau
JOIN wau USING (d)
JOIN mau USING (d)
CROSS JOIN first_day f
ORDER BY activity_date;
