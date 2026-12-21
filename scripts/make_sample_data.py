"""Create SAMPLE complaints in the CFPB download format. The 12 banks are invented."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
MONTHS = pd.period_range("2023-12", "2026-11", freq="M")
# bank: (deposits in $ billions, complaint level compared with a normal bank)
BANKS = {"Bank A": (900, .8), "Bank B": (620, 1.0), "Bank C": (410, .9), "Bank D": (300, 1.0),
         "Bank E": (220, .9), "Bank F": (160, 2.2), "Bank G": (120, 1.0), "Bank H": (90, .9),
         "Bank I": (60, 1.3), "Bank J": (40, 1.0), "Bank K": (25, 2.6), "Bank L": (15, 1.0)}
CHARGE = "Problem with a lender or other company charging your account"
PRODUCTS = {
    "Checking or savings account": (.12, "Checking account", {
        "Managing an account": .48, "Closing an account": .18, "Opening an account": .14,
        CHARGE: .10, "Problem caused by your funds being low": .10}),
    "Credit card": (.10, "General-purpose credit card or charge card", {
        "Problem with a purchase shown on your statement": .34, "Getting a credit card": .18,
        "Fees or interest": .20, "Problem when making payments": .14,
        "Other features, terms, or problems": .14}),
    "Mortgage": (.05, "Conventional home mortgage", {
        "Trouble during payment process": .46, "Struggling to pay mortgage": .24,
        "Applying for a mortgage or refinancing an existing mortgage": .20, "Closing on a mortgage": .10})}
pop = pd.read_csv("data/state_population.csv")
tilt = rng.lognormal(0, .25, len(pop))
tilt[pop.state_code.isin(["FL", "GA", "NV"])] *= 1.6
p_state = pop.population_millions * tilt
p_state /= p_state.sum()

rows = []
for m, month in enumerate(MONTHS):
    for bank, (deposits, level) in BANKS.items():
        for product, (rate, sub, issues) in PRODUCTS.items():
            for issue, share in issues.items():
                expected = deposits * rate * level * share * 1.008 ** m
                if bank == "Bank D" and issue == CHARGE and m >= 32:
                    expected *= 5                       # planted problem: charge disputes
                for _ in range(rng.poisson(expected)):
                    day = month.start_time + pd.Timedelta(days=int(rng.integers(month.days_in_month)))
                    late = .12 if bank == "Bank C" and m >= 28 else .015   # planted: slow replies
                    rows.append((day, product, sub, issue, bank, day + pd.Timedelta(days=int(rng.poisson(1.5))),
                                 "No" if rng.random() < late else "Yes"))
df = pd.DataFrame(rows, columns=["received", "Product", "Sub-product", "Issue", "Company", "sent", "Timely response?"])
n = len(df)
df["State"] = rng.choice(pop.state_code, n, p=p_state)
df["Submitted via"] = rng.choice(["Web", "Phone", "Referral", "Postal mail"], n, p=[.82, .09, .06, .03])
df["Company response to consumer"] = rng.choice(
    ["Closed with explanation", "Closed with monetary relief", "Closed with non-monetary relief"], n, p=[.70, .18, .12])
df["Complaint ID"] = np.arange(9_000_001, 9_000_001 + n)
# Deliberate problems for the SQL to clean up
messy = df.sample(frac=.05, random_state=1).index
df.loc[messy, "Company"] = df.loc[messy, "Company"].str.upper() + ", N.A."
df.loc[df.sample(frac=.01, random_state=2).index, "State"] = np.nan
bad = df.sample(25, random_state=3).index
df.loc[bad, "sent"] = df.loc[bad, "received"] - pd.Timedelta(days=4)
df = pd.concat([df, df.sample(frac=.01, random_state=4)], ignore_index=True)
df["Date received"] = df.received.dt.strftime("%m/%d/%Y")
df["Date sent to company"] = df.sent.dt.strftime("%m/%d/%Y")
for c in ["Sub-issue", "Consumer complaint narrative", "Company public response", "ZIP code", "Tags",
          "Consumer consent provided?"]:
    df[c] = ""
order = ["Date received", "Product", "Sub-product", "Issue", "Sub-issue", "Consumer complaint narrative",
         "Company public response", "Company", "State", "ZIP code", "Tags", "Consumer consent provided?",
         "Submitted via", "Date sent to company", "Company response to consumer", "Timely response?", "Complaint ID"]
df[order].sample(frac=1, random_state=5).to_csv("data/sample_raw.csv", index=False)
pd.DataFrame([(b, d) for b, (d, _) in BANKS.items()], columns=["company_name", "deposits_billions"]
             ).to_csv("data/bank_deposits.csv", index=False)
pd.DataFrame([(b.upper() + ", N.A.", b) for b in BANKS], columns=["raw_name", "clean_name"]
             ).to_csv("data/company_alias.csv", index=False)
print(f"{len(df):,} sample rows")
