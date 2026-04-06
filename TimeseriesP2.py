# Generated from: TimeseriesP2.ipynb
# Converted at: 2026-04-06T15:29:41.137Z
# Next step (optional): refactor into modules & generate tests with RunCell
# Quick start: pip install runcell

import pandas as pd
import matplotlib.pyplot as plt


def plot_publications_over_time(ax):
    df = pd.read_csv("Timeseries.csv")
    years = df.iloc[:, 0]  # Get the first column
    years = df["Year"]  # Replace 'Year' with the actual column name
    year_counts = years.value_counts().sort_index()

    ax.bar(
        year_counts.index.astype(str), year_counts.values, color="#9fadcd"
    )  # Convert years to strings for x-axis labels
    # plt.xlabel('Year')
    # ax.set_ylabel('Number of Publications')
    # plt.title('Histogram of Years')
    # Rotate x labels for better readability
    plt.setp(ax.get_xticklabels(), rotation=90)
    # plt.title('Histogram of Years')
    # ax.set_title('Number of publications per year')


if __name__ == "__main__":
    fig = plt.figure(figsize=(10, 6))
    ax = fig.subplots()
    plot_publications_over_time(ax)
    plt.tight_layout()
    plt.savefig("Year_publication.svg", bbox_inches="tight")
    plt.show()
