"""Turn a CFPB download into data/complaints.csv.

Sample data:  python scripts/prepare_data.py data/sample_raw.csv --sample
Real data:    python scripts/prepare_data.py path/to/complaints.csv
"""
import sys
from pathlib import Path

import pandas as pd

COLUMNS = {"Complaint ID": "complaint_id", "Date received": "date_received",
           "Date sent to company": "date_sent", "Product": "product", "Issue": "issue",
           "Company": "company", "State": "state", "Submitted via": "submitted_via",
           "Company response to consumer": "company_response", "Timely response?": "timely_response"}

files = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(files) != 1:
    sys.exit(__doc__)
try:
    df = pd.read_csv(files[0], usecols=list(COLUMNS), dtype=str)
except ValueError as err:
    sys.exit(f"This file does not have the expected CFPB columns: {err}")
df = df[list(COLUMNS)].rename(columns=COLUMNS)
for c in ("date_received", "date_sent"):
    df[c] = pd.to_datetime(df[c].str[:10], format="mixed").dt.strftime("%Y-%m-%d")
df.to_csv("data/complaints.csv", index=False)
Path("data/SOURCE.txt").write_text("SAMPLE" if "--sample" in sys.argv else "CFPB")
print(f"{len(df):,} rows written to data/complaints.csv")
