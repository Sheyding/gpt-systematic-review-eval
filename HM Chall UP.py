import ast
import json
from collections import defaultdict

import matplotlib.colors as colors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedFormatter, FixedLocator, FuncFormatter
from scipy.stats import chi2_contingency


CSV_PATH = "export.csv"

X_CATEGORIES = {
    "anticipatory": ["anticipatory", "cognitive"],
    "ecosystem-based": ["ecosystem-based"],
    "institutional": ["institutional", "institutional/policy"],
    "social": [
        "behavioral/social",
        "social",
        "social/behavorial",
        "communicaton/information",
    ],
    "structural/physical": ["structural/physical"],
    "technical": ["operational", "technical", "technical/physical", "technological"],
    "economic": [
        "economic/financial",
        "financial",
        "market/ commercial",
        "socio-economic",
    ],
}

Y_CATEGORIES = [
    "environmental",
    "social",
    "institutional",
    "infrastructural",
    "economic",
]

CUSTOM_CMAP = LinearSegmentedColormap.from_list(
    "custom_3color_cmap", ["#c6aecf", "#f5ea9e", "#008B8D"]
)


def parse_json_cell(cell):
    if pd.isna(cell):
        return []
    if isinstance(cell, list):
        return cell
    if isinstance(cell, dict):
        return [cell]
    text = str(cell).strip()
    if not text:
        return []
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        try:
            return ast.literal_eval(text)
        except Exception:
            return []


def build_heatmap_data(df):
    heatmap_data = pd.DataFrame(
        0, index=Y_CATEGORIES, columns=list(X_CATEGORIES), dtype=int
    )
    problem_counts = defaultdict(int)
    challenge_counts = defaultdict(int)

    for _, row in df.iterrows():
        problems = parse_json_cell(row.get("Urban Problems"))
        measures = parse_json_cell(row.get("Adaptation Measures & Challenges"))

        problem_types = set()
        for problem in problems:
            if isinstance(problem, dict):
                problem_types.update(problem.get("type", []))

        challenge_types = set()
        matched_challenges = set()
        for measure in measures:
            if not isinstance(measure, dict):
                continue
            for challenge in measure.get("challenges", []):
                if not isinstance(challenge, dict):
                    continue
                types = set(challenge.get("type", []))
                challenge_types.update(types)
                for category, keywords in X_CATEGORIES.items():
                    if types.intersection(keywords):
                        matched_challenges.add(category)

        for category in matched_challenges:
            challenge_counts[category] += 1

        for problem_category in Y_CATEGORIES:
            if problem_category not in problem_types:
                continue
            problem_counts[problem_category] += 1
            for challenge_category, keywords in X_CATEGORIES.items():
                if challenge_types.intersection(keywords):
                    heatmap_data.loc[problem_category, challenge_category] += 1

    return heatmap_data, problem_counts, challenge_counts


def improved_association_strength_with_significance(df):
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
            expected = (count_i * count_j) / (total - 1)

            a = observed
            b = count_i - observed
            c = count_j - observed
            d = total - count_i - count_j + observed
            table = np.array([[a, b], [c, d]])

            _, p_value, _, _ = chi2_contingency(table)
            assoc_strength.iat[i, j] = observed / expected if expected != 0 else np.nan
            p_values.iat[i, j] = p_value

    return assoc_strength, p_values


def set_axis_labels(ax, x_counts, y_counts, dataframe):
    x_labels = [f"{label}\n(n={x_counts[label]})" for label in dataframe.columns]
    y_labels = [f"{label}\n(n={y_counts[label]})" for label in dataframe.index]
    ax.set_xticklabels(x_labels, rotation=45, ha="right")
    ax.set_yticklabels(y_labels, rotation=0)


def set_decimal_colorbar_labels(cbar, decimals=0):
    ticks = cbar.get_ticks()
    labels = [f"{value:.{decimals}f}" for value in ticks]
    cbar.minorticks_off()
    cbar.ax.yaxis.set_major_locator(FixedLocator(ticks))
    cbar.ax.yaxis.set_major_formatter(FixedFormatter(labels))


def build_tick_values(values, step=0.02):
    minimum = float(np.nanmin(values))
    maximum = float(np.nanmax(values))
    start = np.floor(minimum / step) * step
    end = np.ceil(maximum / step) * step
    tick_count = int(round((end - start) / step)) + 1
    return np.round(start + np.arange(tick_count) * step, 2)


def build_tick_range(values, step=0.02):
    minimum = float(np.nanmin(values))
    maximum = float(np.nanmax(values))
    start = np.floor(minimum / step) * step
    end = np.ceil(maximum / step) * step
    return round(start, 2), round(end, 2)


def main():
    df = pd.read_csv(CSV_PATH)
    df = df[pd.to_numeric(df["Year"], errors="coerce") > 2010]

    heatmap_data, problem_counts, challenge_counts = build_heatmap_data(df)
    assoc_strength_df, p_values_df = improved_association_strength_with_significance(
        heatmap_data
    )
    significance_df = p_values_df < 0.05

    print(problem_counts)
    print(challenge_counts)
    print("Association Strength:")
    print(assoc_strength_df)
    print("\nP-values:")
    print(p_values_df)
    print("\nSignificant at 95% (p < 0.05):")
    print(significance_df)

    plt.figure(figsize=(10, 6))
    tick_min, tick_max = build_tick_range(assoc_strength_df.values, step=0.02)

    ax = sns.heatmap(
        assoc_strength_df,
        annot=True,
        fmt=".2f",
        cmap="PiYG",
        norm=colors.LogNorm(vmin=tick_min, vmax=tick_max),
        cbar_kws={"label": "Association"},
    )
    plt.xlabel("CCA Challege Categories")
    plt.ylabel("Urban Development Constraint Categories")
    set_axis_labels(ax, challenge_counts, problem_counts, heatmap_data)

    tick_values = build_tick_values(assoc_strength_df.values, step=0.02)
    cbar = ax.collections[0].colorbar
    cbar.set_ticks(tick_values)
    set_decimal_colorbar_labels(cbar, decimals=2)

    plt.tight_layout()
    plt.savefig("UPvsChall Heatmap_associations.svg", bbox_inches="tight")
    plt.savefig("UPvsChall Heatmap_associations.png", bbox_inches="tight", dpi=300)
    plt.show()


if __name__ == "__main__":
    main()
