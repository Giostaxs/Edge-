import glob
import os
import pandas as pd

files = glob.glob("trade-logs/*.csv") or glob.glob("*.csv")

if not files:
    print("No CSV files found in trade-logs/")
    os.makedirs("reviews", exist_ok=True)
    with open("reviews/latest-stats.md", "w") as f:
        f.write("# Trading Stats\n\nNo trade log CSV files found.\n")
    raise SystemExit(0)

dfs = [pd.read_csv(f) for f in files]
df = pd.concat(dfs, ignore_index=True)

pnl_col = next((col for col in df.columns if col.strip().lower() in ["pnl", "p&l", "profit", "net profit", "realized pnl", "net pnl"]), None)

if pnl_col is None:
    raise ValueError(f"Could not find a P&L column. Found columns: {list(df.columns)}")

pnl = pd.to_numeric(df[pnl_col].astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce").dropna()

total_trades = len(pnl)
wins = pnl[pnl > 0]
losses = pnl[pnl < 0]
win_rate = (len(wins) / total_trades * 100) if total_trades > 0 else 0.0
total_pnl = pnl.sum()
gross_profit = wins.sum()
gross_loss = abs(losses.sum())
profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float("inf")
avg_win = wins.mean() if len(wins) > 0 else 0.0
avg_loss = losses.mean() if len(losses) > 0 else 0.0

os.makedirs("reviews", exist_ok=True)

report = (
    "# Latest Trading Stats\n\n"
    f"- **Total Trades:** {total_trades}\n"
    f"- **Win Rate:** {win_rate:.2f}% ({len(wins)}W / {len(losses)}L)\n"
    f"- **Total Net P&L:** ${total_pnl:,.2f}\n"
    f"- **Profit Factor:** {profit_factor:.2f}\n"
    f"- **Average Win:** ${avg_win:,.2f}\n"
    f"- **Average Loss:** ${avg_loss:,.2f}\n"
)

with open("reviews/latest-stats.md", "w") as f:
    f.write(report)

print("Successfully generated reviews/latest-stats.md")
