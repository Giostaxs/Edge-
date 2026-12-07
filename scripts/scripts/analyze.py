import glob
import os
import pandas as pd

# Find all CSV files in trade-logs/
files = glob.glob("trade-logs/*.csv")
if not files:  # (or similar condition on line 7)
    print("No CSV files found in trade-logs/")
    exit(0)

dfs = [pd.read_csv(f) for f in files]
df = pd.concat(dfs, ignore_index=True)

# Clean column names for flexible matching
cols = {c.lower().strip(): c for c in df.columns}

# Auto-detect P&L column
pnl_candidates = ['net pnl', 'pnl', 'net p&l', 'p&l', 'profit', 'realized pnl', 'net profit']
pnl_col = next((cols[c] for c in pnl_candidates if c in cols), None)

if not pnl_col:
raise ValueError(f"Could not find a P&L column. Found columns: {list(df.columns)}")

# Clean currency formatting ($ or commas) and convert to numbers
df['clean_pnl'] = (
df[pnl_col]
.astype(str)
.str.replace('$', '', regex=False)
.str.replace(',', '', regex=False)
.astype(float)
)

# Calculate core statistics
total_trades = len(df)
winners = df[df['clean_pnl'] > 0]
losers = df[df['clean_pnl'] < 0]

win_rate = (len(winners) / total_trades * 100) if total_trades > 0 else 0
gross_profit = winners['clean_pnl'].sum()
gross_loss = abs(losers['clean_pnl'].sum())
profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float('inf')
net_pnl = df['clean_pnl'].sum()
avg_win = winners['clean_pnl'].mean() if len(winners) > 0 else 0
avg_loss = losers['clean_pnl'].mean() if len(losers) > 0 else 0
expectancy = (win_rate / 100 * avg_win) + ((1 - win_rate / 100) * avg_loss)

# Build Markdown report
os.makedirs("reviews", exist_ok=True)
report = [
"# 📊 Auto-Generated Trading Statistics\n",
f"**Files Analyzed:** {len(files)} | **Total Trades:** {total_trades}\n",
"## Core Performance Metrics",
"| Metric | Value |",
"| :--- | :--- |",
f"| **Net P&L** | ${net_pnl:,.2f} |",
f"| **Win Rate** | {win_rate:.1f}% ({len(winners)}W / {len(losers)}L) |",
f"| **Profit Factor** | {profit_factor:.2f} |",
f"| **Expectancy per Trade** | ${expectancy:,.2f} |",
f"| **Average Winner** | ${avg_win:,.2f} |",
f"| **Average Loser** | ${avg_loss:,.2f} |\n",
]

# Optional breakdown by Setup or Symbol if present
for tag in ['setup', 'strategy', 'tag', 'symbol', 'ticker']:
if tag in cols:
col_name = cols[tag]
grouped = df.groupby(col_name)['clean_pnl'].agg(
Trades='count',
Net_PnL='sum',
Win_Rate=lambda x: (x > 0).mean() * 100
).reset_index()
report.append(f"## Breakdown by {col_name}")
report.append(f"| {col_name} | Trades | Win Rate | Net P&L |")
report.append("| :--- | :---: | :---: | :---: |")
for _, row in grouped.iterrows():
report.append(f"| {row[col_name]} | {int(row['Trades'])} | {row['Win_Rate']:.1f}% | ${row['Net_PnL']:,.2f} |")
report.append("")

with open("reviews/latest-stats.md", "w", encoding="utf-8") as f:
f.write("\n".join(report))

print("Successfully updated reviews/latest-stats.md")
