-- The last FULL month in the data anchors every "latest 12 months" figure.
CREATE VIEW v_period AS
SELECT CASE WHEN MAX(date_key) = (DATE_TRUNC('month', MAX(date_key)) + INTERVAL '1 month - 1 day')::DATE
            THEN DATE_TRUNC('month', MAX(date_key))
            ELSE DATE_TRUNC('month', MAX(date_key)) - INTERVAL '1 month' END::DATE AS last_month
FROM fact_complaints;

CREATE VIEW v_complaints AS
SELECT f.*, d.month_start, c.company_name, c.deposits_billions, p.product, p.issue,
       CASE WHEN d.month_start >  v.last_month - INTERVAL '12 months' THEN 'Latest 12 months'
            WHEN d.month_start >  v.last_month - INTERVAL '24 months' THEN 'Prior 12 months'
            ELSE 'Older' END AS period
FROM fact_complaints f
JOIN dim_date d USING (date_key)
JOIN dim_company c USING (company_key)
JOIN dim_product p USING (product_key)
CROSS JOIN v_period v
WHERE d.month_start <= v.last_month;

-- 1. Headline numbers
CREATE VIEW q1_kpis AS
SELECT period, COUNT(*) AS complaints,
       ROUND(100.0 * AVG(is_timely), 1) AS timely_pct,
       ROUND(100.0 * AVG(CASE WHEN company_response IN ('Closed with monetary relief', 'Closed with non-monetary relief')
                              THEN 1 ELSE 0 END), 1) AS relief_pct
FROM v_complaints WHERE period <> 'Older'
GROUP BY period ORDER BY period;

-- 2. Monthly trend with change and 3-month average
CREATE VIEW q2_monthly_trend AS
WITH m AS (SELECT month_start, COUNT(*) AS complaints FROM v_complaints GROUP BY month_start)
SELECT month_start, complaints,
       complaints - LAG(complaints) OVER w AS change_vs_prior_month,
       ROUND(AVG(complaints) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS rolling_3m_avg
FROM m WINDOW w AS (ORDER BY month_start) ORDER BY month_start;

-- 3. Bank scorecard. The deposit rate uses checking and savings complaints ONLY.
CREATE VIEW q3_bank_scorecard AS
WITH b AS (
    SELECT company_name, deposits_billions,
           COUNT(*) FILTER (WHERE period = 'Latest 12 months') AS complaints_12m,
           COUNT(*) FILTER (WHERE period = 'Prior 12 months')  AS complaints_prior_12m,
           COUNT(*) FILTER (WHERE period = 'Latest 12 months' AND product = 'Checking or savings account') AS deposit_complaints_12m,
           AVG(is_timely) FILTER (WHERE period = 'Latest 12 months') AS timely
    FROM v_complaints GROUP BY company_name, deposits_billions
)
SELECT company_name, deposits_billions, complaints_12m, complaints_prior_12m,
       ROUND(100.0 * (complaints_12m - complaints_prior_12m) / NULLIF(complaints_prior_12m, 0), 1) AS change_pct,
       ROUND(100.0 * timely, 1) AS timely_pct,
       deposit_complaints_12m,
       ROUND(deposit_complaints_12m / NULLIF(deposits_billions, 0), 2) AS complaints_per_billion,
       RANK() OVER (ORDER BY complaints_12m DESC) AS rank_by_count,
       CASE WHEN deposits_billions > 0 THEN
            RANK() OVER (ORDER BY deposit_complaints_12m / NULLIF(deposits_billions, 0) DESC NULLS LAST) END AS rank_by_rate
FROM b WHERE complaints_12m > 0
ORDER BY rank_by_rate NULLS LAST, rank_by_count;

-- 4. Issues: latest 12 months against the 12 before
CREATE VIEW q4_issue_growth AS
SELECT product, issue,
       COUNT(*) FILTER (WHERE period = 'Latest 12 months') AS complaints_12m,
       COUNT(*) FILTER (WHERE period = 'Prior 12 months')  AS complaints_prior_12m,
       COUNT(*) FILTER (WHERE period = 'Latest 12 months')
         - COUNT(*) FILTER (WHERE period = 'Prior 12 months') AS change,
       ROUND(100.0 * COUNT(*) FILTER (WHERE period = 'Latest 12 months')
             / NULLIF(COUNT(*) FILTER (WHERE period = 'Prior 12 months'), 0) - 100, 1) AS change_pct
FROM v_complaints GROUP BY product, issue ORDER BY change DESC;

-- 5. Spike alerts: a month at least double the usual level AND more than 3 standard
--    deviations above it. "Usual" is the same bank and issue's previous 12 months.
CREATE VIEW q5_spike_alerts AS
WITH months AS (SELECT DISTINCT month_start FROM v_complaints),
pairs  AS (SELECT DISTINCT company_name, product, issue FROM v_complaints),
counts AS (SELECT company_name, product, issue, month_start, COUNT(*) AS n
           FROM v_complaints GROUP BY company_name, product, issue, month_start),
filled AS (    -- months with no complaints must count as zero
    SELECT p.*, m.month_start, COALESCE(c.n, 0) AS complaints
    FROM pairs p CROSS JOIN months m
    LEFT JOIN counts c USING (company_name, product, issue, month_start)
), base AS (
    SELECT *, AVG(complaints) OVER w AS avg_12m, STDDEV_SAMP(complaints) OVER w AS sd_12m, COUNT(*) OVER w AS months_used
    FROM filled
    WINDOW w AS (PARTITION BY company_name, product, issue ORDER BY month_start ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING)
)
SELECT month_start, company_name, product, issue, complaints, ROUND(avg_12m, 1) AS usual_level,
       ROUND(complaints / NULLIF(avg_12m, 0), 1) AS times_usual
FROM base
WHERE months_used = 12 AND complaints >= 10
  AND complaints >= 2 * avg_12m AND complaints > avg_12m + 3 * sd_12m
ORDER BY month_start DESC, times_usual DESC;

-- 6. Timely replies by bank and month
CREATE VIEW q6_timely_by_month AS
SELECT company_name, month_start, COUNT(*) AS complaints, ROUND(100.0 * AVG(is_timely), 1) AS timely_pct
FROM v_complaints GROUP BY company_name, month_start ORDER BY company_name, month_start;

-- 7. States, adjusted for population
CREATE VIEW q7_states AS
SELECT state_code, COUNT(*) AS complaints_12m, s.population_millions,
       ROUND(COUNT(*) / s.population_millions, 1) AS complaints_per_million
FROM v_complaints JOIN dim_state s USING (state_code)
WHERE period = 'Latest 12 months' AND state_code <> 'NA'
GROUP BY state_code, s.population_millions ORDER BY complaints_per_million DESC;

-- One wide table for Tableau Public, which cannot connect to a database
CREATE VIEW tableau_complaints AS
SELECT complaint_id, date_key AS date_received, month_start, company_name, deposits_billions, product, issue,
       state_code, s.population_millions, submitted_via, company_response, is_timely, period
FROM v_complaints JOIN dim_state s USING (state_code);
