import json
import ast
import pandas as pd
import matplotlib.pyplot as plt

# ==== CONFIG ====
CSV_PATH = "export.csv"  # <-- change to your CSV path
YEAR_COL = "Year"
ADAPT_COL = "Adaptation Measures & Challenges"

CHALLENGES_TYPES = {
    "technical": ["operational", "technical", "technical/physical", "technological"],
    "anticipatory": ["anticipatory", "cognitive"],
    # "reactive": ["reactive"],
    "economic": ["economic", "economic/financial", "financial", "market/ commercial"],
    "social": [
        "behavioral/social",
        "social",
        "social/behavorial",
        "socio-economic",
        "communicaton/information",
    ],
    "ecosystem-based": ["ecosystem-based"],
    "structural/physical": ["structural/physical"],
    "institutional": ["institutional", "institutional/policy"],
}


# ==== HELPERS ====
def parse_json_cell(cell):
    """Parse the JSON-like payload robustly."""
    if pd.isna(cell):
        return []
    if isinstance(cell, list):
        return cell
    if isinstance(cell, dict):
        return [cell]
    s = str(cell).strip()
    if not s:
        return []
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        try:
            return ast.literal_eval(s)
        except Exception:
            return []


def challenges_counts_table(
    csv_path=CSV_PATH,
    year_col=YEAR_COL,
    adapt_col=ADAPT_COL,
    min_year=2011,
    unique_per_row=False,
):
    df = pd.read_csv(csv_path)

    records = []
    for _, row in df.iterrows():
        year = int(row[year_col])
        measures = parse_json_cell(row.get(adapt_col, None))

        # - unique_per_row=True: count each TYPE at most once per row.
        # - unique_per_row=False: count every TYPE occurrence in each row.
        present_types = set()
        if isinstance(measures, list):
            for m in measures:
                if not isinstance(m, dict):
                    continue
                for c in m.get("challenges", []):
                    if not isinstance(c, dict):
                        continue
                    c_types = c.get("type", [])
                    if isinstance(c_types, str):
                        c_types = [c_types]

                    for key, keywords in CHALLENGES_TYPES.items():
                        if set(c_types).intersection(keywords):
                            if unique_per_row:
                                present_types.add(key)
                            else:
                                records.append({"Year": year, "Type": key})

        if unique_per_row and not present_types:
            continue

        if unique_per_row:
            for t in present_types:
                records.append({"Year": year, "Type": t})

    if not records:
        raise ValueError(
            "No adaptation measure types found. "
            "Check the CSV path/column names and JSON content."
        )

    long_df = pd.DataFrame(records)

    counts = (
        long_df.groupby(["Year", "Type"])
        .size()
        .reset_index()
        .rename(columns={0: "Count"})
        .sort_values(["Year", "Type"])
    )

    counts = counts[counts["Year"] >= min_year].copy()

    wide = (
        counts.pivot(index="Year", columns="Type", values="Count")
        .fillna(0)
        .astype(int)
        .reindex(columns=CHALLENGES_TYPES.keys(), fill_value=0)
    )

    return wide


def plot_challenges_stackedbar(
    ax,
    csv_path=CSV_PATH,
    year_col=YEAR_COL,
    adapt_col=ADAPT_COL,
    min_year=2011,
    unique_per_row=False,
    colormap="viridis",
    show_table=False,
    title=None,
):
    wide = challenges_counts_table(
        csv_path=csv_path,
        year_col=year_col,
        adapt_col=adapt_col,
        min_year=min_year,
        unique_per_row=unique_per_row,
    )

    if show_table:
        mode = "unique per row" if unique_per_row else "all occurrences"
        print(f"\nCounts table (Year x Type) - {mode}:")
        print(wide)

    wide.plot(
        kind="bar",
        stacked=True,
        ax=ax,
        colormap=colormap,
        edgecolor="black",
    )

    years_sorted = list(wide.index)
    if title:
        ax.set_title(title)
    ax.set_xlabel("")
    ax.set_ylabel("Number of mentions")
    ax.legend(title="Type", loc="upper left")
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.set_ylim(bottom=0)
    ax.set_xlim(-0.5, len(years_sorted) - 0.5)
    ax.set_xticks(range(len(years_sorted)))
    ax.set_xticklabels(years_sorted, rotation=45)

    return ax


if __name__ == "__main__":
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6), sharey=False)
    plot_challenges_stackedbar(
        ax1,
        unique_per_row=True,
        show_table=True,
        title="Type counted once per publication",
    )
    plot_challenges_stackedbar(
        ax2,
        unique_per_row=False,
        show_table=True,
        title="Every type occurrence counted",
    )
    plt.tight_layout()
    plt.savefig("Challenges Stacked Bar Plot Both.svg", bbox_inches="tight")

    fig_unique, ax_unique = plt.subplots(figsize=(12, 6))
    plot_challenges_stackedbar(
        ax_unique,
        unique_per_row=True,
        show_table=False,
        title="Type counted once per publication",
    )
    fig_unique.tight_layout()
    fig_unique.savefig("Challenges Stacked Bar Plot Unique.svg", bbox_inches="tight")

    fig_all, ax_all = plt.subplots(figsize=(12, 6))
    plot_challenges_stackedbar(
        ax_all,
        unique_per_row=False,
        show_table=False,
        title="Every type occurrence counted",
    )
    fig_all.tight_layout()
    fig_all.savefig(
        "Challenges Stacked Bar Plot All Occurrences.svg", bbox_inches="tight"
    )

    plt.show()
