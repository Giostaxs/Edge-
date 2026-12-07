import glob
import os
import re
import pandas as pd

# Point values for common futures roots (add others if needed)
POINT_VALUES = {
    "MNQ": 2.0,
    "NQ": 20.0,
    "MES": 5.0,
    "ES": 50.0,
    "MYM": 0.5,
    "YM": 5.0,
    "M2K": 5.0,
    "RTY": 50.0,
    "MGC": 10.0,
    "GC": 100.0,
    "MCL": 100.0,
    "CL": 1000.0,
}

def get_multiplier(contract, product):
    for val in [str(product), str(contract)]:
        root = re.match(r"^[A-Za-z0-9]+?(?=[FGHJKMNQUVXZ]\d{1,2}$|$)", val.strip().upper())
        symbol = root.group(0) if root else val.strip().upper()
        if symbol in POINT_VALUES:
            return POINT_VALUES[symbol]
    return 1.0

files = glob.glob("trade-logs/*.csv") or glob.glob("*.csv")
os.makedirs("reviews", exist_ok=True)

if not files:
    with open("reviews/latest-stats.md", "w") as f:
        f.write("# Latest Trading Stats\n\nNo CSV files found.\n")
    raise SystemExit(0)

df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

# Filter only Filled orders
df = df[df["Status"].astype(str).str.strip().str.lower() == "filled"].copy()
df["Qty"] = pd.to_numeric(df["Filled Qty"].fillna(df["filledQty"]), errors="coerce").fillna(0)
df["Price"] = pd.to_numeric(df["Avg Fill Price"].fillna(df["avgPrice"]), errors="coerce")
df["Time"] = pd.to_datetime(df["Fill Time"].fillna(df["Timestamp"]), errors="coerce")
df = df.dropna(subset=["Price", "Qty"]).sort_values("Time")

# FIFO matching per contract to compute realized P&L per round-trip trade
open_positions = {}
trade_pnls = []

for _, row in df.iterrows():
    contract = str(row["Contract"]).strip()
    product = str(row.get("Product", "")).strip()
    side = str(row["B/S"]).strip().lower()
    qty = int(row["Qty"])
    price = float(row["Price"])
    mult = get_multiplier(contract, product)

    if qty <= 0:
        continue

    direction = 1 if "buy" in side else -1
    open_positions.setdefault(contract, [])

    while qty > 0 and open_positions[contract] and open_positions[contract][0][0] != direction:
        open_dir, open_qty, open_price = open_positions[contract][0]
        matched = min(qty, open_qty)
        pnl = (price - open_price) * open_dir * matched * mult
        trade_pnls.append(pnl)
        qty -= matched
        if open_qty - matched == 0:
            open_positions[contract].pop(0)
        else:
            open_positions[contract][0] = (open_dir, open_qty - matched, open_price)

    if qty > 0:
        open_positions[contract].append((direction, qty, price))

pnl_series = pd.Series(trade_pnls, dtype=float)
total_trades = len(pnl_series)
wins = pnl_series[pnl_series > 0]
losses = pnl_series[pnl_series < 0]

win_rate = (len(wins) / total_trades * 100) if total_trades > 0 else 0.0
total_pnl = pnl_series.sum()
gross_profit = wins.sum()
gross_loss = abs(losses.sum())
profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float("inf")
avg_win = wins.mean() if len(wins) > 0 else 0.0
avg_loss = losses.mean() if len(losses) > 0 else 0.0

report = (
    "# Latest Trading Stats\n\n"
    f"- **Completed Round-Trip Trades:** {total_trades}\n"
    f"- **Win Rate:** {win_rate:.2f}% ({len(wins)}W / {len(losses)}L)\n"
    f"- **Total Gross P&L:** ${total_pnl:,.2f}\n"
    f"- **Profit Factor:** {profit_factor:.2f}\n"
    f"- **Average Win:** ${avg_win:,.2f}\n"
    f"- **Average Loss:** ${avg_loss:,.2f}\n"
)

with open("reviews/latest-stats.md", "w") as f:
    f.write(report)

print("Successfully generated reviews/latest-stats.md")

