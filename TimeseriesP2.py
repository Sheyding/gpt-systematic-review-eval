import matplotlib.pyplot as plt
import pandas as pd

from HazContiStBar import determine_category


def plot_publications_over_time(ax):
    font_size = plt.rcParams["font.size"] + 2
    df = pd.read_csv("export.csv")
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df = df.dropna(subset=["Year"])
    df["Year"] = df["Year"].astype(int)
    df["Natural Hazard Category"] = df["Natural Hazards"].apply(determine_category)

    all_years = pd.Index(range(df["Year"].min(), df["Year"].max() + 1), name="Year")
    hazard_order = ["flood", "drought", "both"]
    color_map = {"flood": "#94a4c7", "drought": "#cad2e3", "both": "#76839f"}

    counts = (
        df.dropna(subset=["Natural Hazard Category"])
        .groupby(["Year", "Natural Hazard Category"])
        .size()
        .unstack(fill_value=0)
        .reindex(index=all_years, fill_value=0)
        .reindex(columns=hazard_order, fill_value=0)
    )

    bottom = pd.Series(0, index=counts.index)
    for hazard in hazard_order:
        values = counts[hazard]
        ax.bar(
            counts.index,
            values,
            bottom=bottom,
            color=color_map[hazard],
            width=0.8,
            label=hazard.title(),
        )
        bottom += values

    if 2024 in bottom.index:
        ax.text(
            2024,
            bottom.loc[2024] + 1,
            "*",
            ha="center",
            va="bottom",
            fontsize=font_size,
        )

    tick_years = [year for year in counts.index if year % 10 == 0]
    ax.set_xticks(tick_years)
    ax.set_xticklabels(
        [str(year) for year in tick_years], rotation=0, fontsize=font_size
    )
    ax.set_xlabel("Year", fontsize=font_size)
    ax.set_ylabel("Publications", fontsize=font_size)
    ax.tick_params(axis="y", labelsize=font_size)
    ax.legend(loc="upper left", fontsize=font_size)


if __name__ == "__main__":
    fig = plt.figure(figsize=(10, 6))
    ax = fig.subplots()
    plot_publications_over_time(ax)
    plt.tight_layout()
    plt.savefig("Year_publication.svg", bbox_inches="tight")
    plt.show()
