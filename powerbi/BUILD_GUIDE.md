# Build the Power BI dashboard (about 1 to 2 hours)

## 1. Load the data
**Get data > Text/CSV**, and load the five files in `powerbi/data`.
(Or use **Get data > PostgreSQL database** and choose the same five tables in the `bank` schema.)

In Power Query, check that `date_key` and `month_start` are **Date**, and `deposits_billions` is **Decimal number**.

## 2. Connect the tables
In **Model view**, drag these together. All are one-to-many, single direction.

| From (one) | To (many) |
|---|---|
| dim_date[date_key] | fact_complaints[date_key] |
| dim_company[company_key] | fact_complaints[company_key] |
| dim_product[product_key] | fact_complaints[product_key] |
| dim_state[state_code] | fact_complaints[state_code] |

Then:
- Select `dim_date` > **Mark as date table** > `date_key`
- Select `month_label` > **Sort by column** > `month_sort`
- **View > Themes > Browse for themes** > `powerbi/theme.json`

## 3. Add the measures
Copy them one at a time from `measures.dax`. Format the % measures as percentages.

**Then check them.** Put each measure on a card and compare it with `check_numbers.csv`. If one is wrong,
the usual cause is a missing relationship.

## 4. Build three pages
See `results/images/powerbi_overview_preview.png` for the first layout.

**Overview**
| Visual | Fields |
|---|---|
| 4 cards | Complaints 12M, Change %, Timely % 12M, Complaints per $1B Deposits |
| Column chart | month_start, Complaints |
| Bar chart | company_name, Complaints per $1B Deposits |
| Line chart | month_start, Timely %, legend company_name |
| Slicers | product, company_name |

**Bank comparison**
| Visual | Fields |
|---|---|
| Table | company_name, Complaints 12M, Change %, Timely % 12M, Complaints per $1B Deposits, Rank by Rate |
| Scatter | X deposits_billions, Y Complaints per $1B Deposits, details company_name |

Add conditional formatting to Timely % 12M: red below 95%.

**Bank detail (drill-through)**
Add `company_name` to **Drill through**. Use a bar chart of Complaints by issue and a line chart by month.
Test it: right-click a bank on the first page > **Drill through**.

## 5. Save and share
Save as `powerbi/bank_complaints.pbix`. Put screenshots in `results/images` and use them in the README
instead of the preview images.
