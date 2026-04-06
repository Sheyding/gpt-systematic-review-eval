# Generated from: PopulationP2.ipynb
# Converted at: 2026-04-06T15:30:05.862Z
# Next step (optional): refactor into modules & generate tests with RunCell
# Quick start: pip install runcell

import pandas as pd
import matplotlib.pyplot as plt
import re


def plot_case_study_city_populations(ax):
    # Load CSV
    df = pd.read_csv("Population.csv")
    categories = ["<1 million", "1–5 million", "5–10 million", ">10 million"]

    # Flatten all rows into one big string list
    all_text = " ".join(df["Population"].astype(str).tolist())

    # Create regex patterns for each category
    # Note: we handle both "1–5" (en dash) and "1-5" (hyphen) variations
    patterns = {
        "<1 million": r"<1 million|\(<1 million\)",
        "1–5 million": r"1[–-]5 million",
        "5–10 million": r"5[–-]10 million",
        ">10 million": r">10 million",
    }

    # Count occurrences
    counts = {}
    for cat, pat in patterns.items():
        counts[cat] = len(re.findall(pat, all_text))

    # Plot horizontal bar chart
    ax.barh(counts.keys(), counts.values(), color=["#9fadcd"])

    # ax.set_ylabel("Category")
    ax.set_xlabel("Number of occurrences")
    # ax.set_title("City Population Category Counts")


if __name__ == "__main__":
    fig = plt.figure(figsize=(10, 6))
    ax = fig.subplots()
    plot_case_study_city_populations(ax)
    plt.tight_layout()
    plt.savefig("population_publication.svg", bbox_inches="tight")
    plt.show()
