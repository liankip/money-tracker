import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


COLORS = [
    "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7",
    "#DDA0DD", "#98D8C8", "#F7DC6F", "#BB8FCE", "#85C1E9"
]


def generate_pie_chart(data: list[dict], title: str) -> io.BytesIO:
    """Generate a pie chart from category data."""
    if not data:
        return None

    labels = [d["category"] for d in data]
    values = [d["total"] for d in data]
    colors = COLORS[:len(labels)]

    fig, ax = plt.subplots(figsize=(8, 6), facecolor="#1e1e2e")
    ax.set_facecolor("#1e1e2e")

    wedges, texts, autotexts = ax.pie(
        values,
        labels=None,
        autopct="%1.1f%%",
        colors=colors,
        startangle=140,
        pctdistance=0.82,
        wedgeprops=dict(width=0.6, edgecolor="#1e1e2e", linewidth=2)
    )

    for autotext in autotexts:
        autotext.set_color("white")
        autotext.set_fontsize(9)
        autotext.set_fontweight("bold")

    legend_labels = [f"{l}  (Rp {v:,.0f})" for l, v in zip(labels, values)]
    patches = [mpatches.Patch(color=c, label=l) for c, l in zip(colors, legend_labels)]
    ax.legend(handles=patches, loc="lower center", bbox_to_anchor=(0.5, -0.25),
              ncol=2, fontsize=8, frameon=False, labelcolor="white")

    ax.set_title(title, color="white", fontsize=14, fontweight="bold", pad=20)

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="#1e1e2e")
    buf.seek(0)
    plt.close()
    return buf


def generate_bar_chart(income_data: list, expense_data: list, months: list, title: str) -> io.BytesIO:
    """Generate a bar chart comparing income vs expense over months."""
    fig, ax = plt.subplots(figsize=(10, 5), facecolor="#1e1e2e")
    ax.set_facecolor("#1e1e2e")

    x = range(len(months))
    width = 0.35

    bars1 = ax.bar([i - width/2 for i in x], income_data, width, label="Pemasukan",
                   color="#4ECDC4", alpha=0.85, edgecolor="#1e1e2e")
    bars2 = ax.bar([i + width/2 for i in x], expense_data, width, label="Pengeluaran",
                   color="#FF6B6B", alpha=0.85, edgecolor="#1e1e2e")

    ax.set_xticks(list(x))
    ax.set_xticklabels(months, color="white", fontsize=9)
    ax.tick_params(axis="y", colors="white")
    ax.spines["bottom"].set_color("#444")
    ax.spines["left"].set_color("#444")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle="--", alpha=0.3, color="#888")

    for bar in bars1:
        height = bar.get_height()
        if height > 0:
            ax.annotate(f"{height/1e6:.1f}M" if height >= 1e6 else f"{height:,.0f}",
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3), textcoords="offset points",
                        ha="center", va="bottom", color="white", fontsize=7)
    for bar in bars2:
        height = bar.get_height()
        if height > 0:
            ax.annotate(f"{height/1e6:.1f}M" if height >= 1e6 else f"{height:,.0f}",
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3), textcoords="offset points",
                        ha="center", va="bottom", color="white", fontsize=7)

    ax.set_title(title, color="white", fontsize=13, fontweight="bold", pad=15)
    ax.legend(fontsize=9, frameon=False, labelcolor="white")

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="#1e1e2e")
    buf.seek(0)
    plt.close()
    return buf
