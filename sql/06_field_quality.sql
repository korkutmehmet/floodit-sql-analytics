-- 06_field_quality.sql  (Day 2)
-- NULL / empty / '<Other>' placeholder rates for key descriptive fields.
-- UNPIVOT turns the 7 columns into (field, value) rows so one GROUP BY covers all.
-- INCLUDE NULLS is required: by default UNPIVOT silently drops NULL values.
WITH base AS (
  SELECT
    platform,
    geo.country                AS country,
    geo.city                   AS city,
    device.category            AS device_category,
    device.mobile_brand_name   AS mobile_brand,
    device.operating_system    AS operating_system,
    app_info.version           AS app_version
  FROM `firebase-public-project.analytics_153293282.events_*`
)
SELECT
  field,
  COUNT(*)                         AS total_rows,
  COUNTIF(value IS NULL)           AS n_null,
  COUNTIF(value = '')              AS n_empty,
  COUNTIF(value = '<Other>')       AS n_other_placeholder,
  ROUND(100 * COUNTIF(value IS NULL OR value IN ('', '<Other>')) / COUNT(*), 2) AS pct_unusable
FROM base
UNPIVOT INCLUDE NULLS (value FOR field IN
  (platform, country, city, device_category, mobile_brand, operating_system, app_version))
GROUP BY field
ORDER BY pct_unusable DESC;
