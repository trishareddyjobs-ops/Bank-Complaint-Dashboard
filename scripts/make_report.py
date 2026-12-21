"""Draw the preview images and write results/SUMMARY.md and the Power BI check numbers."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

T, IMG = Path("results/tables"), Path("results/images")
BLUE, RED, GRAY, INK, MUTED = "#257de0", "#ec4647", "#b5b5b5", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#cccccc", "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlelocation": "left",
                     "axes.titleweight": "bold", "axes.titlesize": 11, "savefig.dpi": 130})
sample = Path("data/SOURCE.txt").read_text().strip() == "SAMPLE"
tag = "SAMPLE DATA, invented banks" if sample else "Source: CFPB Consumer Complaint Database"


def read(name):
    return pd.read_csv(T / f"{name}.csv", keep_default_na=False, na_values=[""])


kpi = read("01_kpis").set_index("period")
trend = read("02_monthly_trend").assign(month_start=lambda d: pd.to_datetime(d.month_start))
bank, issue, spike = read("03_bank_scorecard"), read("04_issue_growth"), read("05_spike_alerts")
timely, state = read("06_timely_by_month"), read("07_states")
timely["month_start"] = pd.to_datetime(timely.month_start)
now, prior = kpi.loc["Latest 12 months"], kpi.loc["Prior 12 months"]
growth = 100 * (now.complaints / prior.complaints - 1)
rated = bank.dropna(subset=["complaints_per_billion"]).sort_values("complaints_per_billion", ascending=False)
rate = rated.deposit_complaints_12m.sum() / rated.deposits_billions.sum()
last = trend.month_start.max()
recent = timely[timely.month_start > last - pd.DateOffset(months=6)]
recent = recent.assign(ok=recent.complaints * recent.timely_pct / 100).groupby("company_name")[["ok", "complaints"]].sum()
recent = recent[recent.complaints >= 50]
slow = (100 * recent.ok / recent.complaints).sort_values()


def short(text, n=44):
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def cards(fig, items, y=.80, h=.10):
    for i, (label, value) in enumerate(items):
        ax = fig.add_axes([.04 + i * .235, y, .215, h])
        ax.set(xticks=[], yticks=[])
        ax.set_facecolor("#f4f6f9")
        for s in ax.spines.values():
            s.set_visible(False)
        ax.text(.06, .68, label, fontsize=10, color=MUTED, va="center")
        ax.text(.06, .28, value, fontsize=19, weight="bold", va="center")


# Preview 1: Power BI overview page
fig = plt.figure(figsize=(15, 8.6), facecolor="white")
fig.text(.04, .945, "Bank customer complaints: overview", fontsize=18, weight="bold")
fig.text(.04, .917, f"12 months to {last:%B %Y}  |  {tag}  |  Layout preview, not a Power BI screenshot", color=MUTED)
cards(fig, [("Complaints", f"{int(now.complaints):,}"), ("Change vs prior 12 months", f"{growth:+.1f}%"),
            ("Timely responses", f"{now.timely_pct:.1f}%"), ("Complaints per $1B deposits", f"{rate:.2f}")])
ax = fig.add_axes([.05, .45, .42, .27])
ax.bar(trend.month_start, trend.complaints, width=24, color="#c9ddf5", label="Complaints")
ax.plot(trend.month_start, trend.rolling_3m_avg, color=BLUE, lw=2, label="3-month average")
ax.set_title("Monthly complaints")
ax.legend(frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1, 1), ncol=2)
ax = fig.add_axes([.56, .45, .39, .27])
d = rated.head(12)[::-1]
ax.barh(d.company_name, d.complaints_per_billion, color=[RED if v >= 2 * rate else GRAY for v in d.complaints_per_billion])
for i, v in enumerate(d.complaints_per_billion):
    ax.text(v + .05, i, f"{v:.2f}", va="center", fontsize=8)
ax.set_title("Checking and savings complaints per $1B deposits (red = 2x average)")
ax.tick_params(length=0)
ax = fig.add_axes([.05, .07, .42, .27])
worst = slow.index[0]
for name, g in timely[timely.company_name.isin(slow.index)].groupby("company_name"):
    if name != worst and g.complaints.mean() >= 40:
        ax.plot(g.month_start, g.timely_pct, color="#d5d5d5", lw=1)
g = timely[timely.company_name == worst]
ax.plot(g.month_start, g.timely_pct, color=RED, lw=2)
ax.annotate(worst, (g.month_start.iloc[-1], g.timely_pct.iloc[-1]), xytext=(5, 0), textcoords="offset points", weight="bold")
ax.set_title(f"Timely response % by bank ({worst} is lowest in the last 6 months)")
ax = fig.add_axes([.70, .07, .25, .27])
d = issue.head(8)[::-1]
ax.barh([short(i) for i in d.issue], d.change, color=BLUE)
for i, v in enumerate(d.change):
    ax.text(v + 3, i, f"+{v}" if v > 0 else v, va="center", fontsize=8)
ax.set_title("Largest increases by issue", x=-.9)
ax.tick_params(length=0, labelsize=8)
fig.savefig(IMG / "powerbi_overview_preview.png")
plt.close(fig)

# Preview 2: Tableau story with a tile map
TILES = """AK0,0 ME0,10 VT1,9 NH1,10 WA2,0 ID2,1 MT2,2 ND2,3 MN2,4 IL2,5 WI2,6 MI2,7 NY2,8 RI2,9 MA2,10
OR3,0 NV3,1 WY3,2 SD3,3 IA3,4 IN3,5 OH3,6 PA3,7 NJ3,8 CT3,9 CA4,0 UT4,1 CO4,2 NE4,3 MO4,4 KY4,5 WV4,6 VA4,7 MD4,8 DE4,9
AZ5,1 NM5,2 KS5,3 AR5,4 TN5,5 NC5,6 SC5,7 DC5,8 OK6,3 LA6,4 MS6,5 AL6,6 GA6,7 HI7,0 TX7,3 FL7,8""".split()
cmap = LinearSegmentedColormap.from_list("b", ["#e4eefa", BLUE, "#0d3b73"])
val = state.set_index("state_code").complaints_per_million
fig = plt.figure(figsize=(15, 8), facecolor="white")
top = state.iloc[0]
fig.text(.04, .94, f"{top.state_code} has the most complaints per person", fontsize=18, weight="bold")
fig.text(.04, .91, f"12 months to {last:%B %Y}  |  {tag}  |  Layout preview, not a Tableau screenshot", color=MUTED)
ax = fig.add_axes([.03, .05, .55, .80])
for t in TILES:
    code, (r, c) = t[:2], map(int, t[2:].split(","))
    v = val.get(code, 0)
    f = (v - val.min()) / (val.max() - val.min())
    ax.add_patch(plt.Rectangle((c, -r), .95, .95, color=cmap(f)))
    ink = "white" if f > .4 else INK
    ax.text(c + .47, -r + .60, code, ha="center", va="center", color=ink, weight="bold")
    ax.text(c + .47, -r + .28, f"{v:.0f}", ha="center", va="center", color=ink, fontsize=8)
ax.set(xlim=(0, 11), ylim=(-7.1, 1), aspect="equal", title="Complaints per million people")
ax.axis("off")
ax = fig.add_axes([.68, .12, .28, .70])
d = state.head(12)[::-1]
ax.barh(d.state_code, d.complaints_per_million, color=BLUE)
for i, v in enumerate(d.complaints_per_million):
    ax.text(v + .6, i, f"{v:.0f}", va="center", fontsize=9)
ax.set_title("Top 12 states")
ax.tick_params(length=0)
fig.savefig(IMG / "tableau_story_preview.png")
plt.close(fig)


def md(df):
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
                     + ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)])


worst_rate, big = rated.iloc[0], bank.sort_values("rank_by_count").iloc[0]
top_spike = spike.sort_values("times_usual", ascending=False).iloc[0] if len(spike) else None
score = rated.head(12)[["company_name", "complaints_12m", "rank_by_count", "complaints_per_billion", "rank_by_rate", "timely_pct"]].copy()
score.rank_by_rate = score.rank_by_rate.astype(int)
score.columns = ["Bank", "Complaints", "Rank by count", "Per $1B deposits", "Rank by rate", "Timely %"]
note = ("> **Sample data.** The banks are invented and the complaints are computer-generated. These results show that\n"
        "> the project works. They are not findings about real banks.\n\n" if sample else
        "> Complaints are what consumers reported to the CFPB. They are not verified findings of wrongdoing.\n\n")
lines = [f"# Results summary\n\n{note}Period: 12 months to {last:%B %Y}, compared with the 12 months before.\n\n## Main findings"]
lines.append(f"1. **Complaints changed by {growth:+.1f}%**, from {int(prior.complaints):,} to {int(now.complaints):,}. "
             f"Timely responses went from {prior.timely_pct:.1f}% to {now.timely_pct:.1f}%.")
lines.append(f"2. **Raw counts point at the wrong bank.** {big.company_name} has the most complaints ({big.complaints_12m:,}). "
             f"Adjusted for deposits, {worst_rate.company_name} is highest at {worst_rate.complaints_per_billion:.2f} "
             f"checking and savings complaints per $1 billion, against {rate:.2f} overall.")
lines.append(f"3. **{slow.index[0]} answers late most often.** Its timely rate over the last 6 months is {slow.iloc[0]:.1f}%. "
             f"The next lowest is {slow.index[1]} at {slow.iloc[1]:.1f}%.")
if top_spike is not None:
    lines.append(f"4. **Biggest spike:** {top_spike.company_name}, \"{top_spike.issue}\", {pd.to_datetime(top_spike.month_start):%B %Y}: "
                 f"{top_spike.complaints} complaints, {top_spike.times_usual} times the usual level.")
lines.append(f"\n![Overview](images/powerbi_overview_preview.png)\n\n## Bank scorecard\n{md(score)}\n\n## Recommendations\n"
             f"- **{worst_rate.company_name}:** review the main reasons for account complaints, since its rate is the highest for its size.\n"
             f"- **{slow.index[0]}:** check staffing and routing of complaint replies.")
if top_spike is not None:
    lines.append(f"- **{top_spike.company_name}:** investigate what changed just before the spike above.")
lines.append("""
## Limitations
- Deposits measure the size of the checking and savings business only, so card and mortgage complaints are not rate-adjusted.
- Small banks have few complaints, so their rates move a lot by chance.
- The spike test checks many bank and issue pairs. Some alerts will be chance, so treat them as leads.
- A long-running problem raises its own "usual level", so the alert mostly catches the first month.
- State populations are rounded 2020 Census counts.
""")
Path("results/SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")

checks = pd.DataFrame([
    ("Complaints (no filters)", f"{read('00_cleaning_log').row_count.iloc[-1]:,}"), ("Complaints 12M", f"{int(now.complaints):,}"),
    ("Complaints Prior 12M", f"{int(prior.complaints):,}"), ("Change %", f"{growth:.1f}%"), ("Timely % 12M", f"{now.timely_pct:.1f}%"),
    ("Deposit Complaints 12M", f"{rated.deposit_complaints_12m.sum():,}"), ("Complaints per $1B Deposits", f"{rate:.2f}")],
    columns=["measure", "should_equal"])
checks.to_csv("powerbi/check_numbers.csv", index=False)
print("Summary, check numbers and 2 previews written")
