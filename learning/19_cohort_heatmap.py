import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from ecom.cleaning import load_and_clean

INK, MUTED = "#191919", "#666666"

sales = load_and_clean("data/raw/data.csv")
# Dec 2011 is only 9 days, so leave it out
sales = sales[sales["order_date"] < "2011-12-01"]

known = sales.dropna(subset=["customer_id"]).copy()
first = known.groupby("customer_id")["order_date"].transform("min")
known["cohort_month"] = first.dt.to_period("M")
known["months_since"] = ((known["order_date"].dt.year - first.dt.year) * 12
                         + (known["order_date"].dt.month - first.dt.month))
counts = known.groupby(["cohort_month", "months_since"])[
    "customer_id"].nunique().unstack()
retention = counts.div(counts[0], axis=0)

# Month 0 is always 100%, which would swamp the colours, so we leave it out
heat = retention.drop(columns=0)
heat.index = heat.index.astype(str)

# One colour, light to dark: darker = more customers retained
cmap = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#0e3d7e"])
# grey for months that haven't happened yet
cmap.set_bad("#f2f2f2")

fig, ax = plt.subplots(figsize=(11, 6))
im = ax.imshow(np.ma.masked_invalid(heat.to_numpy()), cmap=cmap,
               vmin=0, vmax=0.5, aspect="auto")

ax.set_xticks(range(heat.shape[1]))
ax.set_xticklabels(heat.columns, color=MUTED)
ax.set_yticks(range(heat.shape[0]))
ax.set_yticklabels(heat.index, color=MUTED)

# Write the percentage inside each cell
for i in range(heat.shape[0]):
    for j in range(heat.shape[1]):
        v = heat.iat[i, j]
        if pd.notna(v):
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=8,
                    color="white" if v > 0.3 else INK)

ax.set_title("Cohort retention: share of each month's new customers who come back",
             loc="left", color=INK, fontsize=14)
ax.set_xlabel("Months since first order", color=MUTED)
ax.set_ylabel(
    "First-order month (Dec 2010 includes existing customers)", color=MUTED)
ax.tick_params(length=0)
for side in ax.spines.values():
    side.set_visible(False)

cbar = fig.colorbar(im, ax=ax, format="{x:.0%}")
cbar.outline.set_visible(False)
cbar.ax.tick_params(colors=MUTED, length=0)
cbar.set_label("Share of cohort still buying", color=MUTED)

fig.tight_layout()
fig.savefig("outputs/cohort_heatmap.png", dpi=150)
plt.show()
