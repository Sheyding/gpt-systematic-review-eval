import json
import ast
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import cm
import math

# ==== CONFIG ====
CSV_PATH = "export.csv"  # <-- change to your CSV path
YEAR_COL = "Year"
ADAPT_COL = "Adaptation Measures & Challenges"
CONTINENT_COL = "Continents"  # comma-separated list in each row

CHALLENGES_TYPES = {
    "anticipatory": ["anticipatory", "cognitive"],
    "reactive": ["reactive"],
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


def split_continents(cell):
    """Return list of continents from a comma-separated cell; empty list if none."""
    if pd.isna(cell):
        return []
    if isinstance(cell, list):
        # tolerate list already
        items = cell
    else:
        items = [c.strip() for c in str(cell).split(",")]
    # keep non-empty; don't force to known set so custom regions (e.g., Middle East) remain
    return [c for c in items if c]


# ==== LOAD DATA ====
df = pd.read_csv(CSV_PATH)

# ==== BUILD (Year, Type, Continent) records for each MEASURE that has challenges of each type ====
records = []
for _, row in df.iterrows():
    year = int(row[YEAR_COL])
    measures = parse_json_cell(row.get(ADAPT_COL, None))

    # Split continents; process each continent for this publication
    continents = split_continents(row.get(CONTINENT_COL, None))
    if not continents:
        continue  # skip rows with no continent info; remove this 'continue' if you want a "Unknown" bin

    if isinstance(measures, list):
        for m in measures:
            if not isinstance(m, dict):
                continue

            # Find challenge types present in this specific measure
            measure_types = set()
            challenges = m.get("challenges", [])
            if not isinstance(challenges, list):
                continue

            for c in challenges:
                if not isinstance(c, dict):
                    continue
                c_types = c.get("type", [])
                if isinstance(c_types, str):
                    c_types = [c_types]

                for key, keywords in CHALLENGES_TYPES.items():
                    if set(c_types).intersection(keywords):
                        measure_types.add(key)

            # Only count measures that actually have challenges
            if measure_types:
                for cont in continents:
                    for t in measure_types:
                        records.append({"Year": year, "Type": t, "Continent": cont})

if not records:
    raise ValueError(
        "No adaptation measures with challenges found (or no continents present). "
        "Check the CSV path/column names and JSON/continent content."
    )

long_df = pd.DataFrame(records)

# Group by Year, Type, Continent to count the NUMBER OF MEASURES with challenges of that type
counts = (
    long_df.groupby(["Year", "Type", "Continent"])
    .size()
    .reset_index(name="Count")
    .sort_values(["Continent", "Year", "Type"])
)

# Create complete index to ensure all year-type-continent combinations exist (fill missing with 0)
years_sorted = sorted(counts["Year"].unique())
continents_sorted = sorted(counts["Continent"].unique())
all_types = list(CHALLENGES_TYPES.keys())

# Create a complete MultiIndex of all combinations
from itertools import product
complete_index = pd.MultiIndex.from_tuples(
    list(product(years_sorted, all_types, continents_sorted)),
    names=["Year", "Type", "Continent"]
)

# Reindex to include all combinations, filling missing with 0
counts = (
    counts.set_index(["Year", "Type", "Continent"])
    .reindex(complete_index, fill_value=0)
    .reset_index()
)

# ==== PLOT: one subplot per continent (same color coding per type) ====
palette = cm.get_cmap("tab10", 10)
type_to_color = {t: palette(i) for i, t in enumerate(CHALLENGES_TYPES.keys())}

n = len(continents_sorted)
if n == 0:
    raise ValueError("No continents found to plot.")

cols = 3  # tweak layout if you like
rows = math.ceil(n / cols)

fig, axes = plt.subplots(rows, cols, figsize=(min(18, 6 * cols), 4 * rows), squeeze=False)
axes = axes.flatten()

for idx, cont in enumerate(continents_sorted):
    ax = axes[idx]
    subc = counts[counts["Continent"] == cont]

    for t in CHALLENGES_TYPES.keys():
        sub = subc[subc["Type"] == t].sort_values("Year")
        # Now we always have data points (potentially with 0 counts) for all years
        ax.plot(sub["Year"], sub["Count"], label=t, color=type_to_color[t])

    ax.set_title(f"{cont}")
    ax.set_xlabel("Year")
    ax.set_ylabel("Number of adaptation measures")
    ax.set_xticks(years_sorted)
    ax.set_ylim(bottom=0)
    ax.set_xmargin(0)
    ax.margins(x=0)
    ax.set_xlim(2010, max(years_sorted))
    ax.grid(True, linestyle="--", alpha=0.3)

# remove any unused subplot axes
for j in range(idx + 1, len(axes)):
    fig.delaxes(axes[j])

# One shared legend outside
handles, labels = axes[0].get_legend_handles_labels()
if not handles:
    # if first had no lines, search others
    for ax in axes:
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            break
fig.legend(handles, labels, title="Type", ncol=1, frameon=True, loc="upper right", bbox_to_anchor=(0.98, 0.98))

fig.suptitle("Adaptation measures per Year with challenges of each type — by Continent", y=1.02)
plt.tight_layout()
plt.show()

# ==== OPTIONAL: Wide tables per continent (Year x Type) ====
# Example: print each after reindexing types in canonical order
for cont in continents_sorted:
    wide = (
        counts[counts["Continent"] == cont]
        .pivot(index="Year", columns="Type", values="Count")
        .fillna(0)
        .astype(int)
        .reindex(columns=CHALLENGES_TYPES.keys(), fill_value=0)
    )
    print(f"\nCounts table (Year x Type) — {cont}:")
    print(wide)
