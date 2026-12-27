"""Save report graphics without needing a graphical desktop."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

NAVY = "#18324b"
TEAL = "#008277"
GOLD = "#c25c24"
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "axes.edgecolor": "#bdcbd4",
    "text.color": NAVY, "axes.titleweight": "bold", "axes.titlepad": 14,
    "axes.labelcolor": NAVY, "xtick.color": NAVY, "ytick.color": NAVY,
})


def save(fig, path):
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_monthly(monthly, output):
    labels = monthly.index.strftime("%b\n%Y")
    fig, (sales, buyers) = plt.subplots(2, 1, figsize=(10, 5), sharex=True, layout="constrained")
    sales.bar(labels, monthly.SalesGBP / 1000, color=TEAL)
    sales.set_title("Gross sales (£ thousands)", loc="left")
    buyers.plot(labels, monthly.Customers, marker="o", color=NAVY, linewidth=2)
    buyers.set_title("Distinct buyers per month", loc="left")
    buyers.set_ylim(bottom=0)
    save(fig, output / "monthly.png")


def plot_segments(summary, output):
    fig, ax = plt.subplots(figsize=(9, 5))
    positions = range(len(summary))
    for offset, column, label, color in [
        (-0.19, "CustomerPct", "Customers", NAVY), (0.19, "SalesPct", "Gross sales", TEAL)
    ]:
        bars = ax.barh([i + offset for i in positions], summary[column], height=0.34,
                       color=color, label=label)
        ax.bar_label(bars, fmt="%.1f%%", padding=4)
    ax.set_yticks(positions, summary.index)
    ax.invert_yaxis()
    ax.margins(x=0.15)
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    ax.set_title("Share of customers and sales by segment", loc="left")
    ax.legend(frameon=False, loc="lower right")
    save(fig, output / "segments.png")


def plot_retention(retention, output):
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.imshow(retention, cmap="BuGn", vmin=0, vmax=60, aspect="auto")
    for row, values in enumerate(retention.to_numpy()):
        for age, value in enumerate(values):
            if value >= 0:  # Skip unobserved cells.
                ax.text(age, row, f"{value:.0f}%", ha="center", va="center",
                        color="white" if value >= 36 else NAVY)
    ax.set_yticks(range(len(retention)), retention.index.astype(str))
    ax.set_xticks(retention.columns)
    ax.set_xlabel("Months since first observed purchase")
    ax.set_title("Monthly retention by first purchase month   /   blank = unobserved", loc="left")
    save(fig, output / "retention.png")

    fig, ax = plt.subplots(figsize=(9, 4))
    # Compare the first three cohorts over their shared follow-up period.
    common = retention.iloc[:3, 1:].dropna(axis="columns")
    for (month, rates), color in zip(common.iterrows(), [TEAL, NAVY, GOLD]):
        ax.plot(common.columns, rates, marker="o", label=str(month), color=color)
    ax.set_ylim(bottom=0)
    ax.set_xticks(common.columns)
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.set_xlabel("Months since first observed purchase")
    ax.set_title("Repeat buying in the first three cohorts", loc="left")
    ax.legend(frameon=False, ncol=3, loc="lower right")
    save(fig, output / "curves.png")
