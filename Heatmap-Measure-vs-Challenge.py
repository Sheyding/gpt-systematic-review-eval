import pandas as pd
import json
import seaborn as sns
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from collections import defaultdict
import numpy as np
from scipy.stats import chi2_contingency
import matplotlib.colors as colors

# -----------------------------
# Configuration
# -----------------------------
# Fixed categories for axes
# x_categories = {
# "anticipatory",
# "reactive",
# "economic",
# "ecosystem-based",
# "institutional/policy",
# "behavioral/social",
# "structural/physical",
# "technological"
# }
x_categories = {
    "anticipatory": ["anticipatory", "cognitive"],
    "ecosystem-based": ["ecosystem-based"],
    "institutional": ["institutional", "institutional/policy"],
    "social": [
        "behavioral/social",
        "social",
        "social/behavorial",
        "socio-economic",
        "communicaton/information",
    ],
    "structural/physical": ["structural/physical"],
    "technical": ["operational", "technical", "technical/physical", "technological"],
    "economic": ["economic", "economic/financial", "financial", "market/ commercial"],
}

y_categories = [
    "anticipatory",
    "reactive",
    "ecosystem-based",
    "institutional/policy",
    "behavioral/social",
    "structural/physical",
    "technological",
]

# Custom 3-color gradient
custom_cmap = LinearSegmentedColormap.from_list(
    "custom_3color_cmap", ["#c6aecf", "#f5ea9e", "#008B8D"]
)
# -----------------------------
# Load the data
# -----------------------------
df = pd.read_csv("export.csv")
# Filter rows where Year > 2010
df = df[pd.to_numeric(df["Year"], errors="coerce") > 2010]

# -----------------------------
# Initialize a matrix for counts
# -----------------------------
# heatmap_data = pd.DataFrame(0, index=y_categories, columns=x_categories)
heatmap_data = pd.DataFrame(0, index=list(y_categories), columns=list(x_categories))
measure_counts = defaultdict(int)
challenges_counts = defaultdict(int)

# -----------------------------
# Iterate over rows and count matches
# -----------------------------
for i, row in df.iterrows():
    try:
        measures = json.loads(row["Adaptation Measures & Challenges"])
    except (json.JSONDecodeError, TypeError):
        continue  # Skip malformed rows

    for m in measures:
        m_types = m.get("type", [])
        if isinstance(m_types, str):
            m_types = [m_types]

        y_types_in_measure = [y_type for y_type in y_categories if y_type in m_types]
        for y_type in y_types_in_measure:
            measure_counts[y_type] += 1

        for c in m.get("challenges", []):
            if not isinstance(c, dict):
                continue
            c_types = c.get("type", [])
            if isinstance(c_types, str):
                c_types = [c_types]
            c_types_set = set(c_types)

            for x_type, keywords in x_categories.items():
                if c_types_set.intersection(keywords):
                    challenges_counts[x_type] += 1
                    for y_type in y_types_in_measure:
                        heatmap_data.loc[y_type, x_type] += 1
                        # if x_type=="reactive":
                        # print(i,row)

    # print(i, challenges_types)
    # Update count if a combination exists

print(measure_counts)
print(challenges_counts)


def improved_association_strength_with_significance(df):
    # Marginal sums and total
    row_sums = df.sum(axis=1)
    col_sums = df.sum(axis=0)
    total = df.values.sum()

    n_rows, n_cols = df.shape
    assoc_strength = pd.DataFrame(
        np.zeros((n_rows, n_cols)), index=df.index, columns=df.columns
    )
    p_values = pd.DataFrame(
        np.zeros((n_rows, n_cols)), index=df.index, columns=df.columns
    )

    for i in range(n_rows):
        for j in range(n_cols):
            observed = df.iat[i, j]
            count_i = row_sums.iat[i]
            count_j = col_sums.iat[j]
            # Expected count (improved formula)
            expected = (count_i * count_j) / (total - 1)
            # Construct 2x2 contingency table for chi-squared test
            a = observed
            b = count_i - observed
            c = count_j - observed
            d = total - count_i - count_j + observed
            table = np.array([[a, b], [c, d]])
            # Chi-squared test
            chi2, p, dof, expected_table = chi2_contingency(table)
            assoc_strength.iat[i, j] = observed / expected if expected != 0 else np.nan
            p_values.iat[i, j] = p
    return assoc_strength, p_values


assoc_strength_df, p_values_df = improved_association_strength_with_significance(
    heatmap_data
)

# Add significance flag (True if p < 0.05)
significance_df = p_values_df < 0.05

print("Association Strength:")
print(assoc_strength_df)
print("\nP-values:")
print(p_values_df)
print("\nSignificant at 95% (p < 0.05):")
print(significance_df)
annotations = np.empty_like(assoc_strength_df.values, dtype=object)
for i in range(assoc_strength_df.shape[0]):
    for j in range(assoc_strength_df.shape[1]):
        val = assoc_strength_df.iat[i, j]
        p_val = p_values_df.iat[i, j]
        if not np.isfinite(val):
            annotations[i, j] = ""
            continue
        if p_val < 0.05:
            annotations[i, j] = f"{val:.2f}*"
        else:
            annotations[i, j] = f"{val:.2f}"

annotations = pd.DataFrame(
    annotations, index=assoc_strength_df.index, columns=assoc_strength_df.columns
)

# -----------------------------
# Plot the heatmap
# -----------------------------

# PLOT raw counts
plt.figure(figsize=(10, 6))
ax = sns.heatmap(
    heatmap_data, annot=True, fmt="d", cmap=custom_cmap, cbar_kws={"label": "Count"}
)
plt.title("Adaptation Measures vs. Adaptation Challenge")
plt.xlabel("Adaptation Challenge Type")
plt.ylabel("Adaptation Measures Type")

# Create axis labels without totals
x_labels = list(heatmap_data.columns)
y_labels = list(heatmap_data.index)

# Make y-axis labels horizontal
# ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
ax.set_xticklabels(x_labels, rotation=45, ha="right")
ax.set_yticklabels(y_labels, rotation=0)

plt.tight_layout()
plt.savefig("MaeasvsChall Heat map_count.svg", bbox_inches="tight")
plt.show()

# PLOT association strength
plt.figure(figsize=(10, 6))

assoc_plot_df = assoc_strength_df.replace([np.inf, -np.inf], np.nan)
valid_vals = assoc_plot_df.to_numpy()[np.isfinite(assoc_plot_df.to_numpy())]
if valid_vals.size:
    raw_vmin = float(valid_vals.min())
    raw_vmax = float(valid_vals.max())
    max_dev = max(abs(1.0 - raw_vmin), abs(raw_vmax - 1.0))
    vmin = max(0.0, 1.0 - max_dev)
    vmax = 1.0 + max_dev
else:
    vmin, vmax = 0.5, 1.5

assoc_norm = colors.TwoSlopeNorm(vmin=vmin, vcenter=1.0, vmax=vmax)

ax = sns.heatmap(
    assoc_plot_df,
    annot=annotations,  # Use custom annotations with asterisks
    fmt="s",
    cmap="PiYG",
    norm=assoc_norm,
    linewidths=0.5,
    linecolor="white",
    mask=assoc_plot_df.isna(),
    cbar_kws={"label": "Observed / expected", "shrink": 0.9},
)
plt.title("Association Strength (centered at 1.0)")
plt.xlabel("Adaptation Challenge Type")
plt.ylabel("Adaptation Measures Type")

# Create axis labels without totals
x_labels = list(heatmap_data.columns)
y_labels = list(heatmap_data.index)

# Make y-axis labels horizontal
# ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
ax.set_xticklabels(x_labels, rotation=45, ha="right")
ax.set_yticklabels(y_labels, rotation=0)

plt.tight_layout()
plt.savefig("MaeasvsChall Heat map_associations.svg", bbox_inches="tight")
plt.show()
