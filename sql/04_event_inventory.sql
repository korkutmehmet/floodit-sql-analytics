-- 04_event_inventory.sql  (Day 2)
-- Every event_name with its volume and reach. Drives which events we use later
-- (e.g. level events carry a _quickplay suffix).
SELECT
  event_name,
  COUNT(*)                                             AS events,
  COUNT(DISTINCT user_pseudo_id)                       AS users,
  ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)     AS pct_of_events   -- window over the grouped result
FROM `firebase-public-project.analytics_153293282.events_*`
GROUP BY event_name
ORDER BY events DESC;
