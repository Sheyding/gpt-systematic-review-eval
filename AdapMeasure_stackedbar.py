import json
import ast
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import cm
import country_converter as coco
import re
import math

cc = coco.CountryConverter()

CONTINENTS = {
    "Africa", "Asia", "Europe", "North America", "South America", "Oceania", "Antarctica",
    "Central America", "Middle East"
}

# ==== CONFIG ====
CSV_PATH = "export.csv"  # <-- change to your CSV path
YEAR_COL = "Year"
ADAPT_COL = "Adaptation Measures & Challenges"
CONTINENT_COL = "Continents"  # comma-separated list in each row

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

# If you already have a 'Continents' column in the CSV, keep it.
# Otherwise, build it from 'Geographic Locations' (keeps your original behavior).
if CONTINENT_COL not in df.columns or df[CONTINENT_COL].isna().all():
    if 'Geographic Locations' in df.columns:
        df[CONTINENT_COL] = df['Geographic Locations'].apply(lambda v: determine_geo_stuff(v, 'continent_7'))
    else:
        df[CONTINENT_COL] = None  # fallback

# Coerce Year cleanly
df[YEAR_COL] = pd.to_numeric(df[YEAR_COL], errors="coerce")
df = df.dropna(subset=[YEAR_COL]).copy()
df[YEAR_COL] = df[YEAR_COL].astype(int)

# ==== BUILD (Year, Type, Continent) records where the TYPE APPEARS AT LEAST ONCE IN THE ROW ====
records = []
for _, row in df.iterrows():
    year = int(row[YEAR_COL])
    measures = parse_json_cell(row.get(ADAPT_COL, None))

    # Collect all types present anywhere in this row (dedup per type)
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

    if not present_types:
        continue

    # Split continents; count this row for *each* continent it lists
    continents = split_continents(row.get(CONTINENT_COL, None))
    if not continents:
        continue  # skip rows with no continent info; remove this 'continue' if you want a "Unknown" bin

    for cont in continents:
        for t in present_types:
            records.append({"Year": year, "Type": t, "Continent": cont})

if not records:
    raise ValueError(
        "No adaptation measure types found (or no continents present). "
        "Check the CSV path/column names and JSON/continent content."
    )

long_df = pd.DataFrame(records)

# Group by Year, Type, Continent to count the NUMBER OF ROWS containing that type
counts = (
    long_df.groupby(["Year", "Type", "Continent"])
    .size()
    .reset_index(name="Count")
    .sort_values(["Continent", "Year", "Type"])
)

# ==== PLOT: one subplot per continent (same color coding per type) ====
palette = cm.get_cmap("tab10", 10)
type_to_color = {t: palette(i) for i, t in enumerate(ADAPT_TYPES)}

years_sorted = sorted(counts["Year"].unique())
continents_sorted = sorted(counts["Continent"].unique())

n = len(continents_sorted)
if n == 0:
    raise ValueError("No continents found to plot.")

cols = 3  # tweak layout if you like
rows = math.ceil(n / cols)

fig, axes = plt.subplots(rows, cols, figsize=(min(18, 6*cols), 4*rows), squeeze=False)
axes = axes.flatten()

for idx, cont in enumerate(continents_sorted):
    ax = axes[idx]
    subc = counts[counts["Continent"] == cont]

    for t in ADAPT_TYPES:
        sub = subc[subc["Type"] == t].sort_values("Year")
        if sub.empty:
            # draw nothing for that type on this continent
            continue
        ax.plot(sub["Year"], sub["Count"], label=t, color=type_to_color[t])

    ax.set_title(f"{cont}")
    ax.set_xlabel("Year")
    ax.set_ylabel("Number of publications")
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

fig.suptitle("Rows per Year mentioning at least one adaptation measure of each type — by Continent", y=1.02)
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
        .reindex(columns=ADAPT_TYPES, fill_value=0)
    )
    print(f"\nCounts table (Year x Type) — {cont}:")
    print(wide)
