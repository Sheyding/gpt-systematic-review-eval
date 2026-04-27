# Generated from: HazContiStBar.ipynb
# Converted at: 2026-04-06T15:30:48.072Z
# Next step (optional): refactor into modules & generate tests with RunCell
# Quick start: pip install runcell

import pandas as pd
import country_converter as coco
import matplotlib.pyplot as plt
import re
import numpy as np
from collections import defaultdict

pd.set_option("display.min_rows", 100)
pd.set_option("display.max_rows", 100)


def clean_and_split_line(line):
    """
    Remove all parentheses and their content first,
    then split by commas and clean.
    """
    CONTINENTS = {
        "Africa",
        "Asia",
        "Europe",
        "North America",
        "South America",
        "Oceania",
        "Antarctica",
        "Central America",
        "Middle East",
    }

    # Remove all parentheses and their content
    line_no_parens = re.sub(r"\(.*?\)", "", line)

    # Now split by commas and clean each name
    items = [item.strip() for item in re.split("[,;]", line_no_parens)]

    # drop continents that the LLM put in there
    return [name for name in items if name and name not in CONTINENTS]


def determine_geo_stuff(cc, value, to):
    country_names = clean_and_split_line(value)
    results = []

    for country in country_names:
        continent = cc.convert(names=country, to=to)
        if continent != "not found":
            results.append(continent)

    # remove duplicates
    results = list(set(results))
    if len(results) == 0:
        return None

    return ",".join(results)


def determine_category(text):
    """
    Categorize a text string based on keyword matching (case-insensitive).
    Returns a comma-separated list of matching categories, or None if no matches found.
    """
    if pd.isna(text) or not isinstance(text, str):
        return None

    # define categories
    categories = {
        "flood": ["flood"],
        "drought": ["drought"],
    }

    # case-insensitive search
    search_text = text.lower()
    matched_categories = []

    # Check each category
    for category, keywords in categories.items():
        # Check if any keyword in the category matches
        for keyword in keywords:
            if keyword.lower() in search_text:
                matched_categories.append(category)
                break  # Found a match for this category, move to the next category

    if len(matched_categories) == 0:
        return None
    if len(matched_categories) == 1:
        return matched_categories[0]
    if len(matched_categories) == 2:
        return "both"
    raise Exception("wtf?")
    # Return a comma-separated list or None if no matches
    return ",".join(matched_categories) if matched_categories else None


def get_data():
    print("## reading data")
    df = pd.read_csv("export.csv")
    print("## doing the math")
    cc = coco.CountryConverter()
    df["ISO3 country"] = df["Geographic Locations"].apply(
        lambda value: determine_geo_stuff(cc, value, "ISO3")
    )
    df["Continents"] = df["Geographic Locations"].apply(
        lambda value: determine_geo_stuff(cc, value, "continent_7")
    )
    df["Natural Hazard Category"] = df["Natural Hazards"].apply(determine_category)
    return df


def plot_natural_hazards_by_continent():
    """
    Create separate horizontal bar plots for natural hazards distribution by continent.
    Handles comma-separated continent values by counting each continent separately.
    """

    # Dictionary to store hazard counts per continent
    continent_hazards = defaultdict(lambda: defaultdict(int))

    df = get_data()

    # Process each row
    for idx, row in df.iterrows():
        continents_str = row["Continents"]
        hazards = row["Natural Hazard Category"]

        # Skip rows with missing data
        if pd.isna(continents_str) or pd.isna(hazards):
            continue

        # Split continents by comma and clean
        continents = [cont.strip() for cont in str(continents_str).split(",")]

        # Count this hazard for each continent
        for continent in continents:
            if continent:  # Skip empty strings
                continent_hazards[continent][hazards] += 1

    # Create subplots - calculate grid dimensions
    num_continents = len(continent_hazards)
    if num_continents == 0:
        print("No data found with valid continents and hazards")
        return

    cols = 2
    rows = (num_continents + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(15, 4 * rows))
    if rows == 1:
        axes = [axes] if cols == 1 else axes
    else:
        axes = axes.flatten()

    # Plot each continent
    for i, (continent, hazards_dict) in enumerate(sorted(continent_hazards.items())):
        if i >= len(axes):
            break

        ax = axes[i]

        # Get hazard counts for this continent, sorted by count
        hazard_counts = dict(
            sorted(hazards_dict.items(), key=lambda x: x[1], reverse=True)
        )

        # Create horizontal bar plot
        y_pos = range(len(hazard_counts))
        bars = ax.barh(
            y_pos,
            list(hazard_counts.values()),
            color="#45ad98",
            edgecolor="navy",
            alpha=0.7,
        )

        # Customize subplot
        ax.set_title(f"{continent}", fontsize=14)
        ax.set_xlabel("Number of Publication", fontsize=10)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(list(hazard_counts.keys()))
        ax.grid(axis="x", alpha=0.3, linestyle="--")

        # Add value labels
        for bar, value in zip(bars, hazard_counts.values()):
            ax.text(
                bar.get_width() + 0.1,
                bar.get_y() + bar.get_height() / 2,
                str(value),
                ha="left",
                va="center",
                fontsize=9,
            )

    # Hide unused subplots
    for i in range(num_continents, len(axes)):
        axes[i].set_visible(False)

    plt.suptitle("Natural Hazards Distribution by Continent", fontsize=16)
    plt.tight_layout()
    plt.savefig("HvsC1.svg", bbox_inches="tight")
    plt.show()

    # Print summary
    print(f"\nSummary by Continent:")
    for continent, hazards_dict in sorted(continent_hazards.items()):
        total_rows = sum(hazards_dict.values())
        most_common = max(hazards_dict.items(), key=lambda x: x[1])
        print(
            f"{continent}: {total_rows} total rows, most common hazard: '{most_common[0]}' ({most_common[1]} rows)"
        )


def plot_natural_hazards_by_continent_stacked(ax):
    """
    Create a horizontal stacked bar plot showing natural hazards distribution by continent.
    Each bar represents one continent with hazard categories as stacked segments.
    """
    font_size = plt.rcParams["font.size"] + 2
    # df: pd.DataFrame)
    # Dictionary to store hazard counts per continent
    continent_hazards = defaultdict(lambda: defaultdict(int))

    df = get_data()

    # Process each row
    for idx, row in df.iterrows():
        continents_str = row["Continents"]
        hazards = row["Natural Hazard Category"]

        # Skip rows with missing data
        if pd.isna(continents_str) or pd.isna(hazards):
            continue

        # Split continents by comma and clean
        continents = [cont.strip() for cont in str(continents_str).split(",")]

        # Count this hazard for each continent
        for continent in continents:
            if continent:  # Skip empty strings
                continent_hazards[continent][hazards] += 1

    if len(continent_hazards) == 0:
        print("No data found with valid continents and hazards")
        return

    # Get all unique hazard categories and sort by total counts
    all_hazards = set()
    for hazards_dict in continent_hazards.values():
        all_hazards.update(hazards_dict.keys())
    preferred_hazard_order = ["flood", "drought", "both"]
    all_hazards = [
        hazard for hazard in preferred_hazard_order if hazard in all_hazards
    ] + [
        hazard for hazard in sorted(all_hazards) if hazard not in preferred_hazard_order
    ]

    # Sort continents by total count (descending)
    continent_totals = [
        (cont, sum(hazards_dict.values()))
        for cont, hazards_dict in continent_hazards.items()
    ]
    continents = [
        cont
        for cont, total in sorted(continent_totals, key=lambda x: x[1], reverse=False)
    ]
    display_continents = [
        "South\nAmerica"
        if continent == "South America"
        else "North\nAmerica"
        if continent == "North America"
        else continent
        for continent in continents
    ]

    # Create matrix for stacked bar chart
    hazard_matrix = np.zeros((len(continents), len(all_hazards)))

    for i, continent in enumerate(continents):
        for j, hazard in enumerate(all_hazards):
            hazard_matrix[i, j] = continent_hazards[continent][hazard]

    # Define custom colors
    color_map = {"flood": "#94a4c7", "drought": "#cad2e3", "both": "#76839f"}
    colors = [
        color_map.get(hazard, "#808080") for hazard in all_hazards
    ]  # gray for unknown categories

    # Create stacked horizontal bars
    left = np.zeros(len(continents))
    bars = []

    for j, hazard in enumerate(all_hazards):
        bars.append(
            ax.barh(
                display_continents,
                hazard_matrix[:, j],
                left=left,
                color=colors[j],
                label=hazard,
                alpha=0.8,
            )
        )
        left += hazard_matrix[:, j]

    # Customize the plot
    # ax.set_title('Natural Hazards Distribution by Continent')
    ax.set_xlabel("Number of Mentions", fontsize=font_size)
    ax.set_ylabel("Continent", fontsize=font_size, labelpad=4)
    ax.tick_params(axis="both", labelsize=font_size)
    ax.grid(axis="x", alpha=0.3, linestyle="--")

    # Place the legend in the lower-right corner of the plot.
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(
        handles,
        [label.title() for label in labels],
        loc="lower right",
        ncol=1,
        fontsize=font_size,
    )

    # Print summary
    print(f"\nSummary by Continent (sorted by total count):")
    for continent in continents:
        total_rows = sum(continent_hazards[continent].values())
        most_common = max(continent_hazards[continent].items(), key=lambda x: x[1])
        print(
            f"{continent}: {total_rows} total rows, most common hazard: '{most_common[0]}' ({most_common[1]} rows)"
        )


if __name__ == "__main__":
    # print some columns
    # print(df[['Geographic Locations', 'Continents', 'ISO3 country']])

    # print("rows with missing continent(s):")
    # print(df[df['Continents'].isnull()])

    # print(df[df['Natural Hazard Category'].isnull()][['Natural Hazards', 'Natural Hazard Category']])
    # print(df[['Natural Hazards', 'Natural Hazard Category']])

    # Create the plot
    fig, ax = plt.subplots(figsize=(12, 8))

    # plot_natural_hazards_by_continent()
    plot_natural_hazards_by_continent_stacked(ax)

    plt.tight_layout()
    plt.savefig("HvsC2.svg", bbox_inches="tight")
    plt.show()

    print("## done")
