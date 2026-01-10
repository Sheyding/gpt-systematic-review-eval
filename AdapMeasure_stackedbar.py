import json
import ast
import pandas as pd
import matplotlib.pyplot as plt
import country_converter as coco
import re
from matplotlib import cm

# ==== CONFIG ====
CSV_PATH = "export.csv"  # <-- change to your CSV path
YEAR_COL = "Year"
ADAPT_COL = "Adaptation Measures & Challenges"

# Canonical list of types (7 total)
ADAPT_TYPES = [
    "structural/physical",
    "institutional/policy",
    "technological",
    "behavioral/social",
    "ecosystem-based",
    "anticipatory",
    "reactive",
]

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

cc = coco.CountryConverter()

CONTINENTS = {
    "Africa", "Asia", "Europe", "North America", "South America", "Oceania", "Antarctica",
    "Central America", "Middle East"
}


def clean_and_split_line(line):
    """
    Remove all parentheses and their content first,
    then split by commas and clean.
    """
    # Remove all parentheses and their content
    line_no_parens = re.sub(r"\(.*?\)", "", line)

    # Now split by commas and clean each name
    items = [item.strip() for item in re.split('[,;]', line_no_parens)]

    # drop continents that the LLM put in there
    return [name for name in items if name and name not in CONTINENTS]


def determine_geo_stuff(value, to):
    country_names = clean_and_split_line(value)
    results = []

    for country in country_names:
        continent = cc.convert(names=country, to=to)
        if continent != 'not found':
            results.append(continent)

    # remove duplicates
    results = list(set(results))
    if len(results) == 0:
        return None

    return ','.join(results)

# ==== LOAD DATA ====
df = pd.read_csv(CSV_PATH)

# Coerce Year cleanly
df[YEAR_COL] = pd.to_numeric(df[YEAR_COL], errors="coerce")
df = df.dropna(subset=[YEAR_COL]).copy()
df[YEAR_COL] = df[YEAR_COL].astype(int)

# ==== BUILD (Year, Type) records where the TYPE APPEARS AT LEAST ONCE IN THE ROW ====
# Key change: for each row, we deduplicate types so each row contributes at most 1 count per type.
records = []
for _, row in df.iterrows():
    year = int(row[YEAR_COL])
    measures = parse_json_cell(row.get(ADAPT_COL, None))

    # Collect all types present anywhere in this row
    present_types = set()
    if isinstance(measures, list):
        for m in measures:
            if not isinstance(m, dict):
                continue
            m_types = m.get("type", [])
            if isinstance(m_types, str):
                m_types = [m_types]
            for t in m_types:
                if t in ADAPT_TYPES:
                    present_types.add(t)

    # Create at most one record per (year, type) for this row
    for t in present_types:
        records.append({"Year": year, "Type": t})

if not records:
    raise ValueError(
        "No adaptation measure types found. Check the CSV path/column names and JSON content."
    )

long_df = pd.DataFrame(records)

# Group by Year & Type to count the NUMBER OF ROWS containing that type
counts = (
    long_df.groupby(["Year", "Type"])
    .size()
    .reset_index(name="Count")
    .sort_values(["Year", "Type"])
)

# ==== PLOT (scatter; unique color per type; skip zeros naturally) ====
palette = cm.get_cmap("tab10", 10)
type_to_color = {t: palette(i) for i, t in enumerate(ADAPT_TYPES)}

plt.figure(figsize=(10, 6))
ax = plt.gca()

years_sorted = sorted(counts["Year"].unique())

for t in ADAPT_TYPES:
    sub = counts[counts["Type"] == t]
    # if sub.empty:
    #     continue
    sub = sub.sort_values("Year")
    # LINE PLOT
    ax.plot(sub["Year"], sub["Count"], label=t, color=type_to_color[t])
    # SCATTER PLOT
    #ax.scatter(sub["Year"], sub["Count"], label=t, s=50, color=type_to_color[t], edgecolor="black", linewidth=0.5)

# --- NEW: y-axis starts at 0
ax.set_ylim(bottom=0)

# --- NEW: remove left/right gap between data and axes
ax.set_xmargin(0)          # no extra padding on x
ax.margins(x=0)            # (equivalent; safe across Matplotlib versions)
ax.set_xlim(min(years_sorted), max(years_sorted))  # pin to data endpoints

ax.set_title("Rows per Year mentioning at least one adaptation measure of each type")
ax.set_xlabel("Year")
ax.set_ylabel("Number of publications")
ax.set_xticks(years_sorted)
ax.grid(True, linestyle="--", alpha=0.3)
ax.legend(title="Type", ncol=1, frameon=True)
plt.tight_layout()
plt.xticks(rotation=45)
plt.savefig("adp_measure_scatt plot.svg", bbox_inches='tight')
plt.show()


# ==== OPTIONAL: Wide table (Year x Type) ====
wide = counts.pivot(index="Year", columns="Type", values="Count").fillna(0).astype(int)
print("\nCounts table (Year x Type):")
print(wide.reindex(columns=ADAPT_TYPES, fill_value=0))



# ==== LINE PLOT (your original) ====
palette = cm.get_cmap("tab10", len(ADAPT_TYPES))
type_to_color = {t: palette(i) for i, t in enumerate(ADAPT_TYPES)}

plt.figure(figsize=(10, 6))
ax = plt.gca()

years_sorted = sorted(counts["Year"].unique())

for t in ADAPT_TYPES:
    sub = counts[counts["Type"] == t].sort_values("Year")
    ax.plot(sub["Year"], sub["Count"], label=t, color=type_to_color[t])

ax.set_ylim(bottom=0)
ax.set_xmargin(0)
ax.margins(x=0)
ax.set_xlim(min(years_sorted), max(years_sorted))

ax.set_title("Rows per Year mentioning at least one adaptation measure of each type")
ax.set_xlabel("Year")
ax.set_ylabel("Number of publications")
ax.set_xticks(years_sorted)
ax.grid(True, linestyle="--", alpha=0.3)
ax.legend(title="Type", ncol=1, frameon=True)
plt.tight_layout()
plt.xticks(rotation=45)
plt.savefig("adp_measure_line_plot.svg", bbox_inches="tight")
plt.show()


# ==== STACKED BAR PLOT ====
wide = counts.pivot(index="Year", columns="Type", values="Count").fillna(0).astype(int)
wide = wide.reindex(columns=ADAPT_TYPES, fill_value=0)

ax = wide.plot(
    kind="bar",
    stacked=True,
    figsize=(10, 6),
    colormap="tab10",
    edgecolor="black"
)

# Define custom colors (example hex codes — replace with your preferred palette)
custom_colors = [
  "#94a4c7" #blue gray
  "#c6aecf"  #pastel purple
  "#c12ea4" #bright pink
  "#c5ce98" #light green
  "#cd774f"  #sienna
  "#f5ea9e" #yellow
  "#008B8D"  #teal
]

ax = wide.plot(
    kind="bar",
    stacked=True,
    figsize=(10, 6),
    color=custom_colors[:len(wide.columns)],  # match number of types
    edgecolor="black"
)

ax.set_title("Publications mentioning adaptation measures by type (stacked)")
ax.set_xlabel("Year")
ax.set_ylabel("Number of publications")
ax.legend(title="Type", bbox_to_anchor=(1.05, 1), loc="upper left")
ax.grid(axis="y", linestyle="--", alpha=0.3)

plt.tight_layout()
plt.xticks(rotation=45)
plt.savefig("adp_measure_stacked_bar.svg", bbox_inches="tight")
plt.show()
