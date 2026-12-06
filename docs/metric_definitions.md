# Metric definitions

One definition per metric, matching the SQL in `sql/`. All dates use `event_date`
(the app's reporting date), parsed with `PARSE_DATE('%Y%m%d', event_date)`.

| Metric | Definition | Query |
|---|---|---|
| **User** | One `user_pseudo_id` (an app-instance id: one device + install, so one platform). | all |
| **Active user (day)** | A user with at least one event of any type on that date. | `10` |
| **DAU** | Distinct active users on a date. | `10` |
| **DAU 7-day average** | Mean of DAU over the current and 6 previous dates. | `10` |
| **WAU** | Distinct users active in the 7 days ending on the date (inclusive). | `10` |
| **MAU** | Distinct users active in the 28 days ending on the date (inclusive). 28 rather than 30 so every window has the same weekday mix. | `10` |
| **Stickiness (DAU/MAU)** | DAU ÷ MAU on the same date. Reported only on dates with a complete 28-day window. | `10` |
| **Session** | A run of a user's events with no gap longer than 30 minutes. | `11` |
| **Install date** | Date of the user's earliest `first_open` event. Users with no `first_open` in the data (installed before 2018-06-12) have no install date. | `12`, `13` |
| **Cohort week** | Monday-start week of the install date. | `12` |
| **Day N retained** | Installed user with any event exactly N days after the install date. | `12` |
| **Day N eligible** | Installed user whose install date + N ≤ last date in the data. | `12` |
| **Day N retention** | Day N retained ÷ Day N eligible. | `12` |
| **Funnel step 1** | User has a `first_open` event (new user). | `13` |
| **Funnel step 2** | First `level_start*` event at or after the user's first `first_open`. | `13` |
| **Funnel step 3** | First `level_complete*` event at or after the user's first level start. | `13` |
| **Step conversion** | Users reaching step k ÷ users reaching step k−1. Drop-off = 1 − conversion. | `13` |
