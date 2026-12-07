import glob
import os
import re
import matplotlib.pyplot as plt
import pandas as pd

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
    print("No CSV files found for equity curve.")
    raise SystemExit(0)

df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
df = df[df["Status"].astype(str).str.strip().str.lower() == "filled"].copy()
df["Qty"] = pd.to_numeric(df["Filled Qty"].fillna(df["filledQty"]), errors="coerce").fillna(0)
df["Price"] = pd.to_numeric(df["Avg Fill Price"].fillna(df["avgPrice"]), errors="coerce")
df["Time"] = pd.to_datetime(df["Fill Time"].fillna(df["Timestamp"]), errors="coerce")
df = df.dropna(subset=["Price", "Qty"]).sort_values("Time")

open_positions = {}
closed_trades = []

for _, row in df.iterrows():
    contract = str(row["Contract"]).strip()
    product = str(row.get("Product", "")).strip()
    side = str(row["B/S"]).strip().lower()
    qty = int(row["Qty"])
    price = float(row["Price"])
    fill_time = row["Time"]
    mult = get_multiplier(contract, product)

    if qty <= 0:
        continue

    direction = 1 if "buy" in side else -1
    open_positions.setdefault(contract, [])

    while qty > 0 and open_positions[contract] and open_positions[contract][0][0] != direction:
        open_dir, open_qty, open_price = open_positions[contract][0]
        matched = min(qty, open_qty)
        pnl = (price - open_price) * open_dir * matched * mult
        closed_trades.append({"Time": fill_time, "PnL": pnl})
        qty -= matched
        if open_qty - matched == 0:
            open_positions[contract].pop(0)
        else:
            open_positions[contract][0] = (open_dir, open_qty - matched, open_price)

    if qty > 0:
        open_positions[contract].append((direction, qty, price))

if not closed_trades:
    print("No completed round-trip trades found yet.")
    raise SystemExit(0)

trades_df = pd.DataFrame(closed_trades)
trades_df["Trade Number"] = range(1, len(trades_df) + 1)
trades_df["Cumulative PnL"] = trades_df["PnL"].cumsum()

plt.figure(figsize=(10, 5))
plt.plot(trades_df["Trade Number"], trades_df["Cumulative PnL"], marker="o", linewidth=2, color="#2563eb")
plt.axhline(0, color="gray", linestyle="--", linewidth=1)
plt.title("Prop Account Cumulative P&L (Equity Curve)", fontsize=14, fontweight="bold")
plt.xlabel("Completed Trade #")
plt.ylabel("Cumulative Gross P&L ($)")
plt.grid(True, linestyle=":", alpha=0.6)
plt.tight_layout()
plt.savefig("reviews/equity-curve.png", dpi=150)
plt.close()

print("Successfully generated reviews/equity-curve.png")
