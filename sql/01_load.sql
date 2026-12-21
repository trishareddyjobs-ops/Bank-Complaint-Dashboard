-- Load the files as they are. Cleaning happens in the next step.
DROP SCHEMA IF EXISTS bank CASCADE;
CREATE SCHEMA bank;
SET search_path = bank;

CREATE TABLE raw_complaints (
    complaint_id BIGINT, date_received DATE, date_sent DATE, product TEXT, issue TEXT,
    company TEXT, state TEXT, submitted_via TEXT, company_response TEXT, timely_response TEXT);
CREATE TABLE raw_deposits   (company_name TEXT PRIMARY KEY, deposits_billions NUMERIC);
CREATE TABLE company_alias  (raw_name TEXT PRIMARY KEY, clean_name TEXT NOT NULL);
CREATE TABLE raw_population (state_code CHAR(2) PRIMARY KEY, population_millions NUMERIC);

\copy raw_complaints FROM 'data/complaints.csv' WITH (FORMAT csv, HEADER true)
\copy raw_deposits FROM 'data/bank_deposits.csv' WITH (FORMAT csv, HEADER true)
\copy company_alias FROM 'data/company_alias.csv' WITH (FORMAT csv, HEADER true)
\copy raw_population FROM 'data/state_population.csv' WITH (FORMAT csv, HEADER true)
