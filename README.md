# Bank Customer Complaint Dashboard

Which banks have rising complaints, and are they answering on time?

**Tools:** PostgreSQL, Power BI (DAX), Tableau Public, a little Python for file preparation

> **The included data is a sample.** The 12 banks are invented and the complaints are computer-generated, in the
> format of the CFPB Consumer Complaint Database. See "Use real data" below.

![Overview](results/images/powerbi_overview_preview.png)

*Layout preview drawn from the SQL results. Replace it with your Power BI screenshot.*

## Results
Full write-up: [results/SUMMARY.md](results/SUMMARY.md)

The main lesson: ranking banks by number of complaints mostly shows which bank is biggest. Dividing by deposits
changes the order completely.

## What is in here
| Folder | Contents |
|---|---|
| `sql/` | Load, clean, star schema, quality checks, 7 analysis views, export |
| `results/` | Summary, 9 result tables, 2 layout previews |
| `powerbi/` | Star schema data, DAX measures, theme, build guide, numbers to check against |
| `tableau/` | Ready-to-use data and build guide |
| `scripts/` | Make sample data, prepare a CFPB file, write the summary |

## Data model
```
dim_date ------+
dim_company ---+--- fact_complaints (one row per complaint)
dim_product ---+
dim_state -----+
```

## Run the SQL (Windows)
The results are already included, so this is only needed to rebuild them.

1. Install PostgreSQL from postgresql.org. Remember the password you choose.
2. Open cmd in this folder. Change `16` to your version:
```
set PATH=%PATH%;C:\Program Files\PostgreSQL\16\bin
createdb -U postgres bank_complaints
psql -U postgres -d bank_complaints -f run_all.sql
```
3. To redraw the summary and previews: `pip install pandas matplotlib`, then `python scripts/make_report.py`

## Use real data
1. Go to the CFPB Consumer Complaint Database at consumerfinance.gov. Filter to the last 3 years and to checking or
   savings, credit card and mortgage complaints, then export as CSV.
2. `python scripts/prepare_data.py path\to\complaints.csv`
3. Replace `data/bank_deposits.csv` with real deposits from FDIC BankFind. `company_name` must match the CFPB spelling.
4. Edit `data/company_alias.csv` to merge different spellings of the same bank.
5. Run the SQL and `make_report.py` again, and update this README.

## SQL skills shown
CTEs, window functions (`LAG`, `RANK`, `ROW_NUMBER`, rolling averages), `FILTER`, star schema with foreign keys,
views, data quality checks that stop a bad run
