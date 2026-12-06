-- 08_users_by_country.sql  (Day 2)
-- Top 20 countries by users. A user can appear in >1 country (travel, VPN),
-- so pct_of_all_users is relative to total distinct users and the column can sum to >100.
WITH total AS (
  SELECT COUNT(DISTINCT user_pseudo_id) AS all_users
  FROM `firebase-public-project.analytics_153293282.events_*`
)
SELECT
  geo.country                                               AS country,
  COUNT(DISTINCT user_pseudo_id)                            AS users,
  ROUND(100 * COUNT(DISTINCT user_pseudo_id) / ANY_VALUE(total.all_users), 2) AS pct_of_all_users
FROM `firebase-public-project.analytics_153293282.events_*`
CROSS JOIN total
GROUP BY country
ORDER BY users DESC
LIMIT 20;
