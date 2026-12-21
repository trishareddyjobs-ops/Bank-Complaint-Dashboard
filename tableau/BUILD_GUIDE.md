# Build the Tableau Public story (about 1 hour)

## 1. Load the data
Tableau Public > **Text file** > `tableau/data/complaints_for_tableau.csv`.
Set `state_code` to **Geographic Role > State/Province**.

## 2. Calculated fields
| Name | Formula |
|---|---|
| Complaints | `COUNTD([complaint_id])` |
| Timely % | `AVG([is_timely])` |
| Complaints per Million | `COUNTD([complaint_id]) / MIN([population_millions])` |
| Bank Deposits (LOD) | `{ FIXED [company_name] : MIN([deposits_billions]) }` |
| Deposit Complaints | `COUNTD(IF [product] = "Checking or savings account" THEN [complaint_id] END)` |
| Complaints per $1B | `[Deposit Complaints] / MIN([Bank Deposits (LOD)])` |

`Complaints per Million` is correct only with `state_code` in the view, and `Complaints per $1B` only with `company_name`.

## 3. Sheets
Filter every sheet except the trend to **period = Latest 12 months**.

1. **Map:** state_code, color = Complaints per Million. Exclude `NA`.
2. **Trend:** month_start (continuous month), Complaints.
3. **Banks:** company_name, Complaints per $1B, sorted high to low.
4. **Issues:** issue, Complaints, color = product.

**Check:** the map and bank numbers should match `results/tables/07_states.csv` and `03_bank_scorecard.csv`.

## 4. Dashboard and story
- Put the four sheets on one dashboard. Add **Dashboard > Actions > Filter** so clicking a state filters the rest.
- Make a 3-point story: where complaints are highest, which banks stand out for their size, what to do next.
- See `results/images/tableau_story_preview.png` for a layout idea.

## 5. Publish
**File > Save to Tableau Public As**. Put the link at the top of the README. Everything you publish there is public.
With sample data, write "Sample data, invented banks" on the dashboard.
