-- What was cleaned, and whether the final table can be trusted.
CREATE TABLE cleaning_log AS
SELECT 1 AS step_no, 'Raw rows' AS step, COUNT(*) AS row_count FROM raw_complaints
UNION ALL SELECT 2, 'Duplicate rows removed', COUNT(*) - COUNT(DISTINCT complaint_id) FROM raw_complaints
UNION ALL SELECT 3, 'Bank names corrected', COUNT(*) FROM raw_complaints r JOIN company_alias a ON a.raw_name = TRIM(r.company)
UNION ALL SELECT 4, 'Impossible sent dates blanked', COUNT(DISTINCT complaint_id) FROM raw_complaints WHERE date_sent < date_received
UNION ALL SELECT 5, 'Missing or non-US states set to NA', COUNT(*) FROM fact_complaints WHERE state_code = 'NA'
UNION ALL SELECT 6, 'Final complaints', COUNT(*) FROM fact_complaints;

CREATE TABLE quality_checks AS
SELECT 'Every clean complaint reached the fact table' AS check_name,
       ABS((SELECT COUNT(*) FROM clean_complaints) - (SELECT COUNT(*) FROM fact_complaints)) AS failing_rows
UNION ALL SELECT 'No duplicate complaint IDs', COUNT(*) - COUNT(DISTINCT complaint_id) FROM fact_complaints
UNION ALL SELECT 'No bank listed under two names', COUNT(*) - COUNT(DISTINCT UPPER(company_name)) FROM dim_company
UNION ALL SELECT 'No negative days to company', COUNT(*) FROM fact_complaints WHERE days_to_company < 0;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM bank.quality_checks WHERE failing_rows > 0) THEN
        RAISE EXCEPTION 'A data quality check failed. Run: SELECT * FROM bank.quality_checks;';
    END IF;
END $$;
