-- 13_level_funnel.sql  (Day 5)
-- Ordered funnel per new user: first_open -> first level start -> first level complete,
-- by platform plus an ALL row.
--
-- Ordered means each step must happen AT OR AFTER the previous step's timestamp.
-- Level events are matched with LIKE 'level_start%' / 'level_complete%' because the
-- dataset names them with a suffix (e.g. level_complete_quickplay; see 04_event_inventory).
-- Note: in LIKE, '_' is a single-character wildcard; harmless here, worth knowing.
WITH events AS (
  SELECT user_pseudo_id, platform, event_name, event_timestamp
  FROM `firebase-public-project.analytics_153293282.events_*`
  WHERE event_name = 'first_open'
     OR event_name LIKE 'level_start%'
     OR event_name LIKE 'level_complete%'
),
installs AS (
  SELECT user_pseudo_id, ANY_VALUE(platform) AS platform, MIN(event_timestamp) AS first_open_ts
  FROM events
  WHERE event_name = 'first_open'
  GROUP BY user_pseudo_id
),
starts AS (
  SELECT e.user_pseudo_id, MIN(e.event_timestamp) AS first_start_ts
  FROM events e
  JOIN installs i USING (user_pseudo_id)
  WHERE e.event_name LIKE 'level_start%'
    AND e.event_timestamp >= i.first_open_ts
  GROUP BY e.user_pseudo_id
),
completes AS (
  SELECT e.user_pseudo_id, MIN(e.event_timestamp) AS first_complete_ts
  FROM events e
  JOIN starts s USING (user_pseudo_id)
  WHERE e.event_name LIKE 'level_complete%'
    AND e.event_timestamp >= s.first_start_ts
  GROUP BY e.user_pseudo_id
),
user_funnel AS (                       -- LEFT JOINs keep users who never reach a step
  SELECT
    i.user_pseudo_id,
    i.platform,
    s.first_start_ts    IS NOT NULL AS reached_start,
    c.first_complete_ts IS NOT NULL AS reached_complete
  FROM installs i
  LEFT JOIN starts    s USING (user_pseudo_id)
  LEFT JOIN completes c USING (user_pseudo_id)
)
SELECT
  COALESCE(platform, 'ALL')                                          AS platform,
  COUNT(*)                                                           AS step1_first_open,
  COUNTIF(reached_start)                                             AS step2_level_start,
  COUNTIF(reached_complete)                                          AS step3_level_complete,
  ROUND(SAFE_DIVIDE(COUNTIF(reached_start), COUNT(*)), 4)            AS conv_open_to_start,
  ROUND(SAFE_DIVIDE(COUNTIF(reached_complete), COUNTIF(reached_start)), 4) AS conv_start_to_complete,
  ROUND(SAFE_DIVIDE(COUNTIF(reached_complete), COUNT(*)), 4)         AS conv_open_to_complete,
  ROUND(1 - SAFE_DIVIDE(COUNTIF(reached_start), COUNT(*)), 4)        AS dropoff_step1_to_2,
  ROUND(1 - SAFE_DIVIDE(COUNTIF(reached_complete), COUNTIF(reached_start)), 4) AS dropoff_step2_to_3
FROM user_funnel
GROUP BY ROLLUP (platform)
ORDER BY step1_first_open DESC;
