-- Runs the whole project. From the project folder:
--   psql -U postgres -d bank_complaints -f run_all.sql
\set ON_ERROR_STOP on
\encoding UTF8
SET client_min_messages = warning;
\i sql/01_load.sql
\i sql/02_star_schema.sql
\i sql/03_quality_checks.sql
\i sql/04_analysis_views.sql
\i sql/05_export.sql
\echo 'Done. See results/tables, powerbi/data and tableau/data.'
