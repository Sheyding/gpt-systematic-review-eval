import json
import ast
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import cm

# ==== CONFIG ====
CSV_PATH = "export.csv"  # <-- change to your CSV path
YEAR_COL = "Year"
ADAPT_COL = "Adaptation Measures & Challenges"

# The 7 adaptation types we care about (canonical order for plotting)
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
    """
    Robustly parse the JSON-like payload from the Adaptation Measures column.
    Handles true JSON and common CSV quirks (e.g., single quotes).
    Returns a Python list (possibly empty) of measure dicts.
    """
    if pd.isna(cell):
        return []
    if isinstance(cell, list):
        return cell
    if isinstance(cell, (dict,)):
        return [cell]
    s = str(cell).strip()
    if not s:
        return []
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        # Fall back to ast for non-standard quotes, etc.
        try:
            return ast.literal_eval(s)
        except Exception:
            return []

# ==== LOAD DATA ====
df = pd.read_csv(CSV_PATH)

# Coerce year to integer (drop rows without a valid year)
df[YEAR_COL] = pd.to_numeric(df[YEAR_COL], errors="coerce").dropna().astype(int)
df = df.dropna(subset=[YEAR_COL])

# ==== EXPLODE MEASURES -> (Year, Type) records ====
records = []
for _, row in df.iterrows():
    year = int(row[YEAR_COL])
    measures = parse_json_cell(row.get(ADAPT_COL, None))

    # Each element in `measures` is expected like:
    # {"measure": "...", "type": ["structural/physical", "anticipatory"], ...}
    if isinstance(measures, list):
        for m in measures:
            if not isinstance(m, dict):
                continue
            m_types = m.get("type", [])
            if isinstance(m_types, str):
                m_types = [m_types]
            for t in m_types:
                if t in ADAPT_TYPES:
                    records.append({"Year": year, "Type": t})

# Put into a DataFrame; group by Year & Type to count measures
if len(records) == 0:
    raise ValueError(
        "No adaptation measures found. Check the CSV path/column names and JSON content."
    )

long_df = pd.DataFrame(records)
counts = (
    long_df.groupby(["Year", "Type"])
    .size()
    .reset_index(name="Count")
    .sort_values(["Year", "Type"])
)

# ==== PLOT (scatter; one unique color per type; skip zeros) ====
# Create a distinct color per type using a qualitative colormap with >=7 distinct colors
palette = cm.get_cmap("tab10", 10)  # tab10 has 10 distinct colors; we need 7
type_to_color = {t: palette(i) for i, t in enumerate(ADAPT_TYPES)}

plt.figure(figsize=(10, 6))

years_sorted = sorted(counts["Year"].unique())

for t in ADAPT_TYPES:
    sub = counts[(counts["Type"] == t) & (counts["Count"] > 0)]
    if sub.empty:
        continue  # don't plot zeros / absent points
    # Ensure chronological order for nicer legends/hover tools (if any)
    sub = sub.sort_values("Year")
    plt.plot(
        sub["Year"], sub["Count"],
        label=t,
        # s=50,
        color=type_to_color[t],
        # edgecolor="black",
        # linewidth=0.5,
    )

plt.title("Adaptation Measures per Type by Year")
plt.xlabel("Year")
plt.ylabel("Number of Measures")
plt.xticks(years_sorted, rotation=0)
plt.grid(True, linestyle="--", alpha=0.3)
plt.legend(title="Type", ncol=1, frameon=True)
plt.tight_layout()
plt.show()

# ==== OPTIONAL: If you want a wide (Year x Type) table too ====
# Pivot to a matrix of counts (fills missing with 0)
wide = counts.pivot(index="Year", columns="Type", values="Count").fillna(0).astype(int)
print("\nCounts table (Year x Type):")
print(wide.reindex(columns=ADAPT_TYPES, fill_value=0))
