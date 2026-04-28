import re
from collections import defaultdict
import json
import ast

import matplotlib.colors as colors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter
from scipy.stats import chi2_contingency


CSV_PATH = "export.csv"


MEASURE_ORDER = [
    "structural/physical",
    "ecosystem-based",
    "institutional/policy",
    "behavioral/social",
    "technological",
    "anticipatory",
    "reactive",
]

URBAN_PROBLEM_ORDER = [
    "environmental",
    "social",
    "institutional",
    "infrastructural",
    "economic",
]


def parse_json_cell(cell):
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


def normalize_measure_terms(measures):
    normalized = []
    if isinstance(measures, list):
        for measure in measures:
            if not isinstance(measure, dict):
                continue
            measure_types = measure.get("type", [])
            if isinstance(measure_types, str):
                measure_types = [measure_types]
            for term in measure_types:
                if term in MEASURE_ORDER:
                    normalized.append(term)
    return list(dict.fromkeys(normalized))


def normalize_problem_terms(problems):
    normalized = []
    if isinstance(problems, list):
        for problem in problems:
            if not isinstance(problem, dict):
                continue
            problem_types = problem.get("type", [])
            if isinstance(problem_types, str):
                problem_types = [problem_types]
            for term in problem_types:
                if term in URBAN_PROBLEM_ORDER:
                    normalized.append(term)
    return list(dict.fromkeys(normalized))


def build_contingency_table(df):
    matrix = pd.DataFrame(
        0, index=URBAN_PROBLEM_ORDER, columns=MEASURE_ORDER, dtype=int
    )
    measure_counts = defaultdict(int)
    problem_counts = defaultdict(int)

    for _, row in df.iterrows():
        measures = normalize_measure_terms(
            parse_json_cell(row.get("Adaptation Measures & Challenges"))
        )
        problems = normalize_problem_terms(parse_json_cell(row.get("Urban Problems")))

        if not measures or not problems:
            continue

        for measure in measures:
            measure_counts[measure] += 1
        for problem in problems:
            problem_counts[problem] += 1
        for problem in problems:
            for measure in measures:
                matrix.loc[problem, measure] += 1

    return matrix, measure_counts, problem_counts


def compute_association_strength(heatmap_data):
    observed = heatmap_data.to_numpy(dtype=float)
    chi2, p, _, expected = chi2_contingency(observed)
    assoc_strength = observed / expected
    p_values = np.full_like(observed, np.nan, dtype=float)

    total = observed.sum()
    row_sums = observed.sum(axis=1)
    col_sums = observed.sum(axis=0)

    for i in range(observed.shape[0]):
        for j in range(observed.shape[1]):
            table = np.array(
                [
                    [observed[i, j], row_sums[i] - observed[i, j]],
                    [
                        col_sums[j] - observed[i, j],
                        total - row_sums[i] - col_sums[j] + observed[i, j],
                    ],
                ]
            )
            _, cell_p, _, _ = chi2_contingency(table, correction=False)
            p_values[i, j] = cell_p

    assoc_strength_df = pd.DataFrame(
        assoc_strength, index=heatmap_data.index, columns=heatmap_data.columns
    )
    p_values_df = pd.DataFrame(
        p_values, index=heatmap_data.index, columns=heatmap_data.columns
    )
    significant_df = p_values_df < 0.05
    return assoc_strength_df, p_values_df, significant_df


def plot_heatmap(heatmap_data, measure_counts, problem_counts, assoc_strength_df):
    plt.figure(figsize=(10, 6))
    ax = sns.heatmap(
        assoc_strength_df,
        annot=True,
        fmt=".2f",
        cmap="PiYG",
        norm=colors.LogNorm(
            vmin=assoc_strength_df.values.min(), vmax=assoc_strength_df.values.max()
        ),
        cbar_kws={"label": "Association"},
    )
    plt.xlabel("CCA Measures Categories")
    plt.ylabel("Urban Development Constraint Categories")

    x_labels = [
        f"{label}\n(n={measure_counts[label]})" for label in heatmap_data.columns
    ]
    y_labels = [f"{label}\n(n={problem_counts[label]})" for label in heatmap_data.index]
    ax.set_xticklabels(x_labels, rotation=45, ha="right")
    ax.set_yticklabels(y_labels, rotation=0)

    tick_values = [0.98, 0.99, 1.00, 1.01, 1.02, 1.03]
    cbar = ax.collections[0].colorbar
    cbar.set_ticks(tick_values)
    cbar.set_ticklabels([f"{value:.2f}" for value in tick_values])
    cbar.ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.2f}"))

    plt.tight_layout()
    plt.savefig("UPvsMeas Heat map_associations.svg", bbox_inches="tight")
    plt.show()


def main():
    df = pd.read_csv(CSV_PATH)
    heatmap_data, measure_counts, problem_counts = build_contingency_table(df)
    assoc_strength_df, p_values_df, significant_df = compute_association_strength(
        heatmap_data
    )

    print(measure_counts)
    print(problem_counts)
    print("Association Strength:")
    print(assoc_strength_df)
    print("\nP-values:")
    print(p_values_df)
    print("\nSignificant at 95% (p < 0.05):")
    print(significant_df)

    plot_heatmap(heatmap_data, measure_counts, problem_counts, assoc_strength_df)


if __name__ == "__main__":
    main()
