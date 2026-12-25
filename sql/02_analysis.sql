-- Comparison period for response times. It stops before 7 October 2026, when North East and South
-- Western times came under review.
CREATE OR REPLACE VIEW response_period AS
SELECT DATE '2025-10-01' AS first_month, DATE '2026-09-01' AS last_month;

-- Latest 12 months of clinical data.
CREATE OR REPLACE VIEW clinical_period AS
SELECT DATE '2025-08-01' AS first_month, DATE '2026-07-01' AS last_month;

CREATE OR REPLACE VIEW service_ethnicity AS
WITH totals AS (
    SELECT service_code, level, ethnic_group, SUM(people) AS people
    FROM clean_ethnicity
    GROUP BY ALL
    UNION ALL
    SELECT 'ENG', level, ethnic_group, SUM(people)
    FROM clean_ethnicity
    GROUP BY ALL
)
SELECT *, people / SUM(people) OVER (PARTITION BY service_code, level) AS share
FROM totals;

CREATE OR REPLACE VIEW service_area AS
WITH lsoa AS (
    SELECT * FROM clean_lsoa
    UNION ALL
    SELECT * REPLACE ('ENG' AS service_code) FROM clean_lsoa
)
SELECT
    service_code,
    COUNT(*) AS lsoas,
    SUM(people_2022) AS people_2022,
    SUM(imd_score * people_2022) / SUM(people_2022) AS imd_score,
    COALESCE(SUM(people_2022) FILTER (imd_decile <= 2), 0) / SUM(people_2022) AS share_most_deprived_fifth,
    COALESCE(SUM(people_2022) FILTER (is_rural), 0) / SUM(people_2022) AS share_rural
FROM lsoa
GROUP BY service_code;

-- Averages use total time over total incidents. NHS England combines months of 90th centiles as a
-- mean weighted by incidents, so the same is done here.
CREATE OR REPLACE VIEW service_response AS
SELECT
    service_code,
    COUNT(*) AS months,
    SUM(incidents) AS incidents,
    SUM(c1_total_seconds) / SUM(c1_incidents) / 60 AS c1_mean_min,
    SUM(c1_p90_seconds * c1_incidents) / SUM(c1_incidents) / 60 AS c1_p90_min,
    SUM(c2_total_seconds) / SUM(c2_incidents) / 60 AS c2_mean_min,
    SUM(c2_p90_seconds * c2_incidents) / SUM(c2_incidents) / 60 AS c2_p90_min,
    SUM(handover_total_seconds) / SUM(handovers) / 60 AS handover_mean_min,
    SUM(handovers_over_30_min) / SUM(handovers) AS share_handovers_over_30
FROM clean_response, response_period
WHERE month BETWEEN first_month AND last_month
GROUP BY service_code;

CREATE OR REPLACE VIEW service_clinical AS
SELECT
    service_code,
    measure,
    COUNT(*) AS months,
    SUM(patients) AS patients,
    SUM(amount) / SUM(patients) AS value
FROM clean_clinical, clinical_period
WHERE month BETWEEN first_month AND last_month AND amount IS NOT NULL AND patients IS NOT NULL
GROUP BY service_code, measure;

CREATE OR REPLACE VIEW service_summary AS
SELECT
    a.*,
    r.* EXCLUDE (service_code),
    1000.0 * r.incidents / a.people_2022 AS incidents_per_1000
FROM service_area AS a
INNER JOIN service_response AS r USING (service_code);

CREATE OR REPLACE VIEW monthly_response AS
SELECT
    month,
    service_code,
    c1_total_seconds / c1_incidents / 60 AS c1_mean_min,
    c1_p90_seconds / 60 AS c1_p90_min,
    c2_total_seconds / c2_incidents / 60 AS c2_mean_min,
    c2_p90_seconds / 60 AS c2_p90_min,
    handover_total_seconds / handovers / 60 AS handover_mean_min
FROM clean_response
WHERE month >= DATE '2018-04-01';

-- A&E shares over 12 months, weighted by each month's attendances. Hidden small values are never
-- filled in: the England and regional rows used here have none.
CREATE OR REPLACE VIEW ae_shares AS
SELECT
    breakdown,
    area,
    category,
    SUM(share * attendances) / SUM(attendances) AS share,
    SUM(attendances) AS attendances,
    COUNT(*) AS months
FROM raw_ae
GROUP BY ALL;
