-- Clean the data, then build one fact table and four dimensions.
CREATE TABLE clean_complaints AS
WITH ranked AS (
    SELECT r.*,
           COALESCE(a.clean_name, TRIM(r.company)) AS company_name,
           ROW_NUMBER() OVER (PARTITION BY r.complaint_id ORDER BY r.date_sent DESC NULLS LAST) AS copy_no
    FROM raw_complaints r
    LEFT JOIN company_alias a ON a.raw_name = TRIM(r.company)
)
SELECT complaint_id, date_received,
       CASE WHEN date_sent >= date_received THEN date_sent END AS date_sent,   -- impossible dates become blank
       product, COALESCE(issue, 'Not stated') AS issue, company_name,
       COALESCE(p.state_code, 'NA') AS state_code,                            -- 'NA' = missing or not a US state
       COALESCE(submitted_via, 'Not stated') AS submitted_via,
       COALESCE(company_response, 'Not stated') AS company_response,
       CASE WHEN timely_response = 'Yes' THEN 1 ELSE 0 END AS is_timely
FROM ranked
LEFT JOIN raw_population p ON p.state_code = ranked.state
WHERE copy_no = 1
  AND product IN ('Checking or savings account', 'Credit card', 'Mortgage');

CREATE TABLE dim_date AS
SELECT d::DATE AS date_key, DATE_TRUNC('month', d)::DATE AS month_start,
       EXTRACT(YEAR FROM d)::INT AS year, EXTRACT(QUARTER FROM d)::INT AS quarter,
       EXTRACT(MONTH FROM d)::INT AS month_no, TO_CHAR(d, 'Mon YYYY') AS month_label,
       (EXTRACT(YEAR FROM d) * 100 + EXTRACT(MONTH FROM d))::INT AS month_sort
FROM GENERATE_SERIES(
    (SELECT DATE_TRUNC('year', MIN(date_received)) FROM clean_complaints),
    (SELECT DATE_TRUNC('year', MAX(date_received)) + INTERVAL '1 year - 1 day' FROM clean_complaints),
    INTERVAL '1 day') d;
ALTER TABLE dim_date ADD PRIMARY KEY (date_key);

CREATE TABLE dim_company AS
SELECT ROW_NUMBER() OVER (ORDER BY c.company_name)::INT AS company_key, c.company_name, d.deposits_billions
FROM (SELECT DISTINCT company_name FROM clean_complaints) c
LEFT JOIN raw_deposits d USING (company_name);
ALTER TABLE dim_company ADD PRIMARY KEY (company_key);

CREATE TABLE dim_product AS
SELECT ROW_NUMBER() OVER (ORDER BY product, issue)::INT AS product_key, product, issue
FROM (SELECT DISTINCT product, issue FROM clean_complaints) p;
ALTER TABLE dim_product ADD PRIMARY KEY (product_key);

CREATE TABLE dim_state AS
SELECT state_code::TEXT, population_millions FROM raw_population
UNION ALL SELECT 'NA', NULL;
ALTER TABLE dim_state ADD PRIMARY KEY (state_code);

CREATE TABLE fact_complaints (
    complaint_id BIGINT PRIMARY KEY,
    date_key     DATE NOT NULL REFERENCES dim_date,
    company_key  INT  NOT NULL REFERENCES dim_company,
    product_key  INT  NOT NULL REFERENCES dim_product,
    state_code   TEXT NOT NULL REFERENCES dim_state,
    submitted_via TEXT NOT NULL, company_response TEXT NOT NULL,
    is_timely INT NOT NULL, days_to_company INT);
INSERT INTO fact_complaints
SELECT c.complaint_id, c.date_received, co.company_key, p.product_key, c.state_code,
       c.submitted_via, c.company_response, c.is_timely, c.date_sent - c.date_received
FROM clean_complaints c
JOIN dim_company co USING (company_name)
JOIN dim_product p USING (product, issue);
CREATE INDEX ON fact_complaints (company_key, date_key);
ANALYZE;
