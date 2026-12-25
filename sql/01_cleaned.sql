-- Raw text tables become typed views. The indicator codes come from NHS England's indicator list.

-- One row per service (or England) per month. Times are in seconds. '.' means not available.
CREATE OR REPLACE VIEW clean_response AS
SELECT
    make_date(CAST(r."Year" AS INTEGER), CAST(r."Month" AS INTEGER), 1) AS month,
    CASE WHEN r."Org Code" = 'Eng' THEN 'ENG' ELSE r."Org Code" END AS service_code,
    TRY_CAST(r."A7" AS DOUBLE) AS incidents,
    TRY_CAST(r."A8" AS DOUBLE) AS c1_incidents,
    TRY_CAST(r."A24" AS DOUBLE) AS c1_total_seconds,
    TRY_CAST(r."A26" AS DOUBLE) AS c1_p90_seconds,
    TRY_CAST(r."A10" AS DOUBLE) AS c2_incidents,
    TRY_CAST(r."A30" AS DOUBLE) AS c2_total_seconds,
    TRY_CAST(r."A32" AS DOUBLE) AS c2_p90_seconds,
    TRY_CAST(r."A140" AS DOUBLE) AS handovers,
    TRY_CAST(r."A141" AS DOUBLE) AS handover_total_seconds,
    TRY_CAST(r."A145" AS DOUBLE) AS handovers_over_30_min
FROM raw_ambsys AS r
WHERE r."Org Code" = 'Eng' OR r."Org Code" IN (SELECT service_code FROM services);

-- Clinical measures as a count (or total time) over a number of patients.
CREATE OR REPLACE VIEW clean_clinical AS
WITH monthly AS (
    SELECT
        make_date(CAST(r."Year" AS INTEGER), CAST(r."Month" AS INTEGER), 1) AS month,
        CASE WHEN r."Org Code" = 'Eng' THEN 'ENG' ELSE r."Org Code" END AS service_code,
        r.*
    FROM raw_ambco AS r
    WHERE r."Org Code" = 'Eng' OR r."Org Code" IN (SELECT service_code FROM services)
)
SELECT month, service_code, 'rosc' AS measure,
    TRY_CAST("R1r" AS DOUBLE) AS amount, TRY_CAST("R1n" AS DOUBLE) AS patients FROM monthly
UNION ALL
SELECT month, service_code, 'survival_30d',
    TRY_CAST("R6s" AS DOUBLE), TRY_CAST("R6n" AS DOUBLE) FROM monthly
UNION ALL
SELECT month, service_code, 'survival_30d_utstein',
    TRY_CAST("R7s" AS DOUBLE), TRY_CAST("R7n" AS DOUBLE) FROM monthly
UNION ALL
SELECT month, service_code, 'stemi_care_bundle',
    TRY_CAST("M4b" AS DOUBLE), TRY_CAST("M4n" AS DOUBLE) FROM monthly
UNION ALL
SELECT month, service_code, 'stemi_call_to_treatment',
    TRY_CAST("M3m" AS DOUBLE) * TRY_CAST("M3n" AS DOUBLE), TRY_CAST("M3n" AS DOUBLE) FROM monthly
UNION ALL
SELECT month, service_code, 'stroke_call_to_hospital',
    TRY_CAST("K1m" AS DOUBLE) * TRY_CAST("K1n" AS DOUBLE), TRY_CAST("K1n" AS DOUBLE) FROM monthly;

-- One row per small area, joined to its service.
CREATE OR REPLACE VIEW clean_lsoa AS
SELECT
    m.lsoa_code,
    m.service_code,
    CAST(i."Total population: mid 2022" AS BIGINT) AS people_2022,
    CAST(i."Index of Multiple Deprivation (IMD) Score" AS DOUBLE) AS imd_score,
    CAST(i."Index of Multiple Deprivation (IMD) Decile (where 1 is most deprived 10% of LSOAs)" AS INTEGER)
        AS imd_decile,
    r.is_rural
FROM lsoa_service AS m
LEFT JOIN raw_iod AS i ON i."LSOA code (2021)" = m.lsoa_code
LEFT JOIN raw_rural AS r ON r.lsoa_code = m.lsoa_code;

-- Census 2021 ethnic groups with the names used by the census. level is 'group' (5) or 'detail' (19).
CREATE OR REPLACE VIEW clean_ethnicity AS
SELECT
    m.service_code,
    e.level,
    e.ethnic_group,
    e.people
FROM raw_ethnicity AS e
INNER JOIN lsoa_service AS m USING (lsoa_code);
