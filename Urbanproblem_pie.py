import json
from itertools import chain

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

# Define problem categories
ALL_CATEGORIES = [
    "social",
    "economic",
    "infrastructural",
    "institutional",
    "environmental",
]


def get_urban_problem_colors():
    cmap = plt.get_cmap("managua")
    if len(ALL_CATEGORIES) > 1:
        return [cmap(i / (len(ALL_CATEGORIES) - 1)) for i in range(len(ALL_CATEGORIES))]
    return [cmap(0.5)]


def get_urban_problem_legend_handles():
    colors = get_urban_problem_colors()
    return [
        Patch(facecolor=colors[i], label=cat.capitalize())
        for i, cat in enumerate(ALL_CATEGORIES)
    ]


def plot_urban_problems_pies(
    axes,
    show_legend=True,
    csv_path="export.csv",
):
    font_size = plt.rcParams["font.size"] + 2
    df = pd.read_csv(csv_path)
    continent_counts = {}
    for i, row in df.iterrows():
        try:
            problems = json.loads(row["Urban Problems"])  # Parse JSON string
        except (json.JSONDecodeError, TypeError):
            print("skipping row", i)
            continue  # Skip if invalid JSON

        # Collect all types and deduplicate using a set
        all_types = set()
        for item in problems:
            all_types.update(item["type"])

        # Split continents by comma and clean
        continents_str = row["Continents"]
        continents = [cont.strip() for cont in str(continents_str).split(",")]

        # Count this hazard for each continent
        for continent in continents:
            # Initialize continent dictionary if not present
            if continent not in continent_counts:
                continent_counts[continent] = {cat: 0 for cat in ALL_CATEGORIES}
            # use this to only count each problem type once
            # Count occurrences of each category
            # for cat in ALL_CATEGORIES:
            # if cat in all_types:
            #    continent_counts[continent][cat] += 1
            # use this to count every urban problem
            for item in problems:
                for t in item["type"]:
                    continent_counts[continent][t] += 1

    count_df = pd.DataFrame(continent_counts).fillna(0)
    count_df = count_df.reindex(ALL_CATEGORIES)
    colors = get_urban_problem_colors()

    if hasattr(axes, "flatten"):
        flat_axes = list(axes.flatten())
    else:
        flat_axes = list(chain.from_iterable(axes))
    fig = flat_axes[0].figure
    continent_names = list(count_df.columns)
    for ax, continent in zip(flat_axes, continent_names):
        values = count_df[continent].tolist()
        ax.pie(values, colors=colors, labels=None, autopct=None)
        ax.text(
            0.5,
            1.08,
            continent,
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=font_size + 2,
        )
        ax.set_axis_off()
    for ax in flat_axes[len(continent_names) :]:
        ax.set_axis_off()

    if show_legend:
        legend_handles = get_urban_problem_legend_handles()
        legend_font_size = font_size + 2
        fig.legend(
            handles=legend_handles,
            title="Urban Development Constraint Categories",
            loc="lower center",
            bbox_to_anchor=(0.5, 0.02),
            ncol=2,
            fontsize=legend_font_size,
            title_fontsize=legend_font_size,
        )

    return fig, axes


def main():
    fig, axes = plt.subplots(3, 2, figsize=(10, 12))
    plot_urban_problems_pies(axes=axes)
    print("Plotted urban problems by continent.")
    plt.savefig("urban-problem-stacked-bar.svg", bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
