-- 11_sessions_per_user.sql  (Day 3)
-- Sessions rebuilt from raw timestamps: a new session starts when a user has
-- no events for > 30 minutes (standard analytics definition).
-- session_start_events is the SDK's own session event, kept as a cross-check.
WITH ev AS (
  SELECT
    user_pseudo_id,
    platform,
    event_name,
    event_timestamp,                                            -- microseconds
    LAG(event_timestamp) OVER (PARTITION BY user_pseudo_id
                               ORDER BY event_timestamp) AS prev_ts
  FROM `firebase-public-project.analytics_153293282.events_*`
),
flagged AS (
  SELECT
    *,
    IF(prev_ts IS NULL                                          -- user's first event
       OR event_timestamp - prev_ts > 30 * 60 * 1000000,        -- gap > 30 min
       1, 0) AS is_new_session
  FROM ev
),
per_user AS (
  SELECT
    user_pseudo_id,
    ANY_VALUE(platform)               AS platform,
    SUM(is_new_session)               AS sessions,
    COUNTIF(event_name = 'session_start') AS session_start_events
  FROM flagged
  GROUP BY user_pseudo_id
)
SELECT
  COALESCE(platform, 'ALL')                         AS platform,    -- ROLLUP's total row has platform = NULL
  COUNT(*)                                          AS users,
  SUM(sessions)                                     AS sessions_30min_rule,
  SUM(session_start_events)                         AS session_start_events,
  ROUND(AVG(sessions), 2)                           AS avg_sessions_per_user,
  APPROX_QUANTILES(sessions, 2)[OFFSET(1)]          AS median_sessions_per_user
FROM per_user
GROUP BY ROLLUP (platform)
ORDER BY users DESC;
