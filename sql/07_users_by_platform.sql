-- 07_users_by_platform.sql  (Day 2)
-- user_pseudo_id is an app-instance id, so each user belongs to one platform;
-- that is why summing users across platforms is valid here (check: sum = total users).
SELECT
  platform,
  COUNT(DISTINCT user_pseudo_id)                                        AS users,
  ROUND(100 * COUNT(DISTINCT user_pseudo_id)
        / SUM(COUNT(DISTINCT user_pseudo_id)) OVER (), 2)               AS pct_users,
  COUNT(*)                                                              AS events,
  ROUND(COUNT(*) / COUNT(DISTINCT user_pseudo_id), 1)                   AS events_per_user
FROM `firebase-public-project.analytics_153293282.events_*`
GROUP BY platform
ORDER BY users DESC;
