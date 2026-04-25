import re

import matplotlib.pyplot as plt
import pandas as pd

from HazContiStBar import determine_category


POPULATION_ORDER = ["<1 million", "1–5 million", "5–10 million", ">10 million"]
POPULATION_DISPLAY_LABELS = {
    "<1 million": "<1\nmillion",
    "1–5 million": "1-5\nmillion",
    "5–10 million": "5-10\nmillion",
    ">10 million": "≥10\nmillion",
}
POPULATION_PATTERNS = {
    "<1 million": r"<1 million|\(<1 million\)",
    "1–5 million": r"1[–-]5 million",
    "5–10 million": r"5[–-]10 million",
    ">10 million": r">10 million",
}


def get_population_categories(text):
    if pd.isna(text) or not isinstance(text, str):
        return []

    return [
        category
        for category in POPULATION_ORDER
        if re.findall(POPULATION_PATTERNS[category], text)
    ]


def plot_case_study_city_populations(ax):
    font_size = plt.rcParams["font.size"] + 2
    df = pd.read_csv("export.csv")
    df["Natural Hazard Category"] = df["Natural Hazards"].apply(determine_category)
    df["Population Categories"] = df["Population"].apply(get_population_categories)

    hazard_order = ["flood", "drought", "both"]
    color_map = {"flood": "#94a4c7", "drought": "#cad2e3", "both": "#76839f"}
    population_hazards = {
        category: {hazard: 0 for hazard in hazard_order}
        for category in POPULATION_ORDER
    }

    for _, row in df.iterrows():
        hazard = row["Natural Hazard Category"]
        population_categories = row["Population Categories"]

        if pd.isna(hazard) or not population_categories:
            continue

        for category in population_categories:
            population_hazards[category][hazard] += 1

    hazard_matrix = pd.DataFrame.from_dict(population_hazards, orient="index")[
        hazard_order
    ]
    display_labels = [
        POPULATION_DISPLAY_LABELS[category] for category in hazard_matrix.index
    ]

    left = pd.Series(0, index=hazard_matrix.index)
    for hazard in hazard_order:
        values = hazard_matrix[hazard]
        ax.barh(
            display_labels,
            values,
            left=left,
            color=color_map[hazard],
            alpha=0.8,
            label=hazard.title(),
        )
        left += values

    ax.set_xlabel("Number of Publications", fontsize=font_size)
    ax.set_ylabel("Population of City", fontsize=font_size, labelpad=10)
    ax.tick_params(axis="both", labelsize=font_size)
    ax.grid(axis="x", alpha=0.3, linestyle="--")
    ax.legend(loc="upper right", fontsize=font_size)


if __name__ == "__main__":
    fig = plt.figure(figsize=(10, 6))
    ax = fig.subplots()
    plot_case_study_city_populations(ax)
    plt.tight_layout()
    plt.savefig("population_publication.svg", bbox_inches="tight")
    plt.show()
