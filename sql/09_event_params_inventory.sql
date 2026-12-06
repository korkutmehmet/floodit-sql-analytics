-- 09_event_params_inventory.sql  (Day 2)  -- first UNNEST
-- event_params is ARRAY<STRUCT<key, value STRUCT<string_value, int_value, float_value, double_value>>>.
-- "FROM t, UNNEST(event_params) AS ep" = one output row per (event, param), like Mongo $unwind.
-- The comma is a CROSS JOIN: events with an EMPTY array disappear from the result.
-- Shows which value.* field each key actually uses (reading the wrong one returns NULL, no error).
-- Cost note: event_params is the heaviest column; this is the most expensive Week 1 query.
SELECT
  event_name,
  ep.key                                        AS param_key,
  COUNT(*)                                      AS n_rows,
  COUNTIF(ep.value.string_value IS NOT NULL)    AS n_string,
  COUNTIF(ep.value.int_value    IS NOT NULL)    AS n_int,
  COUNTIF(ep.value.float_value  IS NOT NULL)    AS n_float,
  COUNTIF(ep.value.double_value IS NOT NULL)    AS n_double
FROM `firebase-public-project.analytics_153293282.events_*`,
  UNNEST(event_params) AS ep
GROUP BY event_name, param_key
ORDER BY event_name, n_rows DESC;
