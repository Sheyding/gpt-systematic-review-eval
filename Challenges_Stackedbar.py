import json
import ast
import pandas as pd
import matplotlib.pyplot as plt

# ==== CONFIG ====
CSV_PATH = "export.csv"  # <-- change to your CSV path
YEAR_COL = "Year"
ADAPT_COL = "Adaptation Measures & Challenges"

CHALLENGES_TYPES = {
    "anticipatory": ["anticipatory", "cognitive"],
    # "reactive": ["reactive"],
    "economic": ["economic", "economic/financial", "financial", "market/ commercial"],
    "ecosystem-based": ["ecosystem-based"],
    "institutional": ["institutional", "institutional/policy"],
    "social": ["behavioral/social", "social", "social/behavorial", "socio-economic", "communicaton/information"],
    "structural/physical": ["structural/physical"],
    "technical": ["operational", "technical", "technical/physical", "technological"]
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

def build_counts_table(
    csv_path=CSV_PATH,
    year_col=YEAR_COL,
    adapt_col=ADAPT_COL,
    min_year=2010,
):
    df = pd.read_csv(csv_path)

    records = []
    for _, row in df.iterrows():
        year = int(row[year_col])
        measures = parse_json_cell(row.get(adapt_col, None))

        present_types = set()
        if isinstance(measures, list):
            for m in measures:
                if not isinstance(m, dict):
                    continue
                for c in m.get("challenges"):
                    c_types = c.get("type", [])
                    if isinstance(c_types, str):
                        c_types = [c_types]

                    for key, keywords in CHALLENGES_TYPES.items():
                        if set(c_types).intersection(keywords):
                            present_types.add(key)

        if not present_types:
            continue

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
        .reset_index(name="Count")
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
    min_year=2010,
    colormap="viridis",
    show_table=False,
):
    wide = build_counts_table(
        csv_path=csv_path,
        year_col=year_col,
        adapt_col=adapt_col,
        min_year=min_year,
    )

    if show_table:
        print("\nCounts table (Year x Type):")
        print(wide)

    wide.plot(
        kind="bar",
        stacked=True,
        ax=ax,
        colormap=colormap,
        edgecolor="black",
    )

    years_sorted = list(wide.index)
    ax.set_title("Publications per year mentioning at least one adaptation challenge type")
    ax.set_xlabel("")
    ax.set_ylabel("Number of mentions")
    ax.legend(title="Type", bbox_to_anchor=(1.05, 1), loc="upper left")
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.set_ylim(bottom=0)
    ax.set_xlim(-0.5, len(years_sorted) - 0.5)
    ax.set_xticks(range(len(years_sorted)))
    ax.set_xticklabels(years_sorted, rotation=45)

    return ax


if __name__ == "__main__":
    fig, ax = plt.subplots(figsize=(12, 6))
    plot_challenges_stackedbar(ax, show_table=True)
    plt.tight_layout()
    plt.savefig("Challenges Stacked Bar Plot.svg", bbox_inches="tight")
    plt.show()
