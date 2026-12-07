import glob
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

# 1. Load all CSV files in trade-logs/
files = sorted(glob.glob("trade-logs/*.csv"))
if not files:
print("No CSV files found in trade-logs/")
exit(0)

dfs = [pd.read_csv(f) for f in files]
df = pd.concat(dfs, ignore_index=True)

# 2. Auto-detect P&L and Date columns
cols = {c.lower().strip(): c for c in df.columns}
pnl_candidates = ['net pnl', 'pnl', 'net p&l', 'p&l', 'profit', 'realized pnl', 'net profit']
pnl_col = next((cols[c] for c in pnl_candidates if c in cols), None)

if not pnl_col:
raise ValueError(f"Could not find a P&L column. Found: {list(df.columns)}")

date_candidates = ['date', 'time', 'close time', 'exit time', 'open time', 'entry time', 'timestamp']
date_col = next((cols[c] for c in date_candidates if c in cols), None)

if date_col:
df['parsed_date'] = pd.to_datetime(df[date_col], errors='coerce')
df = df.sort_values('parsed_date').reset_index(drop=True)

# 3. Clean P&L and compute Equity & Drawdown
df['clean_pnl'] = (
df[pnl_col]
.astype(str)
.str.replace('$', '', regex=False)
.str.replace(',', '', regex=False)
.astype(float)
)

df['trade_num'] = range(1, len(df) + 1)
df['cum_pnl'] = df['clean_pnl'].cumsum()
df['peak'] = df['cum_pnl'].cummax().clip(lower=0)
df['drawdown'] = df['cum_pnl'] - df['peak']

max_dd = df['drawdown'].min()
final_pnl = df['cum_pnl'].iloc[-1]

# 4. Build a clean two-panel dark-mode chart
plt.style.use('dark_background')
fig, (ax1, ax2) = plt.subplots(
2, 1, figsize=(11, 7), sharex=True, gridspec_kw={'height_ratios': [2.2, 1]}
)
fig.patch.set_facecolor('#0d1117')
for ax in (ax1, ax2):
ax.set_facecolor('#161b22')
ax.grid(True, linestyle='--', alpha=0.25, color='#8b949e')
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

# Top Panel: Cumulative Equity Curve
line_color = '#3fb950' if final_pnl >= 0 else '#f85149'
ax1.plot(df['trade_num'], df['cum_pnl'], color=line_color, linewidth=2.2, label='Cumulative P&L')
ax1.axhline(0, color='#8b949e', linewidth=1, linestyle=':')
ax1.fill_between(df['trade_num'], df['cum_pnl'], 0, color=line_color, alpha=0.12)
ax1.set_title(f'Equity Curve & Drawdown | Net P&L: ${final_pnl:,.2f} | Max Drawdown: ${max_dd:,.2f}',
fontsize=13, fontweight='bold', pad=14, color='#f0f6fc')
ax1.set_ylabel('Cumulative P&L ($)', fontsize=10, color='#c9d1d9')
ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter('${x:,.0f}'))

# Bottom Panel: Drawdown Depth
ax2.fill_between(df['trade_num'], df['drawdown'], 0, color='#f85149', alpha=0.45)
ax2.plot(df['trade_num'], df['drawdown'], color='#f85149', linewidth=1.2)
ax2.set_ylabel('Drawdown ($)', fontsize=10, color='#c9d1d9')
ax2.set_xlabel('Trade Number (Chronological)', fontsize=10, color='#c9d1d9')
ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter('${x:,.0f}'))

plt.tight_layout()
os.makedirs("reviews", exist_ok=True)
chart_path = "reviews/equity-curve.png"
plt.savefig(chart_path, dpi=150)
print(f"Saved chart to {chart_path}")

# 5. Embed the chart image into reviews/latest-stats.md if not already linked
stats_file = "reviews/latest-stats.md"
img_markdown = "\n## 📈 Equity Curve & Drawdown\n![Equity Curve](equity-curve.png)\n"

if os.path.exists(stats_file):
with open(stats_file, "r", encoding="utf-8") as f:
content = f.read()
if "equity-curve.png" not in content:
with open(stats_file, "w", encoding="utf-8") as f:
f.write(content + img_markdown)
