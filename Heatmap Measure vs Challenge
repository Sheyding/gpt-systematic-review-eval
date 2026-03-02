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
x_categories = [
    "structural/physical",
    "ecosystem-based",
    "institutional/policy",
    "behavioral/social",
    "technological",
    "anticipatory",
    "reactive"
]

y_categories = [
    "environmental",
    "social",
    "institutional",
    "infrastructural",
    "economic"
]

# Custom 3-color gradient
custom_cmap = LinearSegmentedColormap.from_list(
    "custom_3color_cmap",
    ["#c6aecf","#c12ea4", "#492169"]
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
heatmap_data = pd.DataFrame(0, index=y_categories, columns=x_categories)
problem_counts=defaultdict(int)
measure_counts=defaultdict(int)
# -----------------------------
# Iterate over rows and count matches
# -----------------------------
for _, row in df.iterrows():
    try:
        problems = json.loads(row['Urban Problems'])
        measures = json.loads(row['Adaptation Measures & Challenges'])
    except (json.JSONDecodeError, TypeError):
        continue  # Skip malformed rows

    # Collect all unique problem types for this row
    problem_types = set()
    for p in problems:
        problem_types.update(p.get("type", []))

    # Collect all unique adaptation measure types (ignore 'challenges')
    measure_types = set()
    for m in measures:
        measure_types.update(m.get("type", []))
        for y_type in y_categories:
            if y_type in m.get("type", []):
                measure_counts[y_type] += 1

    # Update count if a combination exists
    for y_type in y_categories:
        if y_type in problem_types:
            problem_counts[y_type] += 1
            for x_type in x_categories:
                if x_type in measure_types:
                    heatmap_data.loc[y_type, x_type] += 1

def improved_association_strength_with_significance(df):
    # Marginal sums and total
    row_sums = df.sum(axis=1)
    col_sums = df.sum(axis=0)
    total = df.values.sum()
    
    n_rows, n_cols = df.shape
    assoc_strength = pd.DataFrame(np.zeros((n_rows, n_cols)), index=df.index, columns=df.columns)
    p_values = pd.DataFrame(np.zeros((n_rows, n_cols)), index=df.index, columns=df.columns)
    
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

assoc_strength_df, p_values_df = improved_association_strength_with_significance(heatmap_data)

# Add significance flag (True if p < 0.05)
significance_df = p_values_df < 0.05

print("Association Strength:")
print(assoc_strength_df)
print("\nP-values:")
print(p_values_df)
print("\nSignificant at 95% (p < 0.05):")
print(significance_df)


# -----------------------------
# Plot the heatmap
# -----------------------------
plt.figure(figsize=(10, 6))
ax=sns.heatmap(heatmap_data, annot=True, fmt="d", cmap=custom_cmap, cbar_kws={'label': 'Count'})
plt.title("Urban Problem Types vs. Adaptation Measure Types")
plt.xlabel("Adaptation Measure Type")
plt.ylabel("Urban Problem Type")
# Make y-axis labels horizontal
ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
plt.tight_layout()
plt.show()

# PLOT association strength
plt.figure(figsize=(10, 6))
ax = sns.heatmap(
    assoc_strength_df,
    annot=True,
    fmt=".2f",
    cmap="PiYG",
    norm=colors.LogNorm(vmin=assoc_strength_df.values.min(), vmax=assoc_strength_df.values.max()),
    cbar_kws={'label': 'Association'}
)
plt.title("Urban Problem Type vs. Adaptation Measure Type")
plt.xlabel("Adaptation Measure Type")
plt.ylabel("Urban Problem Type")

# Create x-axis labels with counts
x_labels = [f"{label}\n(n={measure_counts[label]})" for label in heatmap_data.columns]

# Create y-axis labels with counts
y_labels = [f"{label}\n(n={problem_counts[label]})" for label in heatmap_data.index]

# Make y-axis labels horizontal
#ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
ax.set_xticklabels(x_labels, rotation=45, ha='right')
ax.set_yticklabels(y_labels, rotation=0)

tick_values = [0.98, 0.99, 1.00, 1.01, 1.02, 1.03]
cbar = ax.collections[0].colorbar
cbar.set_ticks(tick_values)
cbar.set_ticklabels(["0.98", "0.99", "1.00", "1.01","1.02", "1.03"])

plt.tight_layout()
plt.savefig("UPvsMeas Heat map_associations.svg", bbox_inches='tight')
plt.show()
