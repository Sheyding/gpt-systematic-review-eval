"""Co-occurrence of CCA challenge categories (Supplementary Fig. SX6).

Responds to Reviewer 2 (comment 2): how often do challenges from different
categories (institutional, social, economic, technical, structural/physical,
ecosystem-based, anticipatory) occur together?

Three levels are analysed, all for publications from 2011-2024 (Year > 2010,
as in Fig. 3):

1. Single challenge: share of challenges that the LLM coded with two or more
   categories, and which category pairs these are.
2. Adaptation measure: categories of all challenges reported for one measure.
3. Article: categories of all challenges reported in one article.

For levels 2 and 3, every pair of categories gets a presence/absence 2x2 table.
Association strength = observed joint presence / expected joint presence under
independence (n_i * n_j / N); 1 = independence, > 1 = co-occur more often than
chance. Each pair is tested with a chi-squared test (Yates-corrected, as
scipy's chi2_contingency does for 2x2 tables), and p-values are adjusted with
Benjamini-Hochberg over the 21 category pairs.

A keyword screen also checks how challenges that mention costs or funding were
coded, because the "economic" category is rare.

Usage (from the repository root):
    uv run Heatmap-Challenge-vs-Challenge.py

Outputs (repository root):
    Challenge vs Challenge Heatmap_associations.svg
    challenge_cooccurrence_article_level.csv
    challenge_cooccurrence_measure_level.csv
    multi_coded_challenge_pairs.csv
"""

import collections
import itertools
import json
import re

import matplotlib.colors as colors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.gridspec import GridSpec
import pandas as pd
from scipy.stats import chi2_contingency

# -----------------------------
# Configuration
# -----------------------------
# Same mapping of LLM challenge types to categories as in
# Heatmap-Measure-vs-Challenge.py (Fig. 3), so the marginals match Fig. 3.
# Set FIX_SPELLING = True to also map the spelling variants that occur in
# export.csv but are not matched by the Fig. 3 keywords (14 labels in total).
FIX_SPELLING = False

challenge_categories = {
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
if FIX_SPELLING:
    challenge_categories["social"] += ["social/behavioral", "communication/information"]
    challenge_categories["economic"] += ["economic/finance", "market/commercial"]

CATS = list(challenge_categories)

LABELS = {
    "anticipatory": "Anticipatory",
    "ecosystem-based": "Ecosystem-based",
    "institutional": "Institutional",
    "social": "Social",
    "structural/physical": "Structural/physical",
    "technical": "Technical",
    "economic": "Economic",
}

# Keyword screen for challenges that mention money
FINANCIAL_PATTERN = re.compile(
    r"\b(cost|costs|costly|fund|funds|funding|financ\w*|budget\w*|afford\w*|"
    r"money|expens\w*|invest\w*|subsid\w*|tariff\w*)\b",
    re.IGNORECASE,
)

# -----------------------------
# Load the data
# -----------------------------
df = pd.read_csv("export.csv")
df = df[pd.to_numeric(df["Year"], errors="coerce") > 2010].reset_index(drop=True)


def categorise(types):
    """Map a challenge's LLM type list to the set of challenge categories."""
    if isinstance(types, str):
        types = [types]
    types = set(types or [])
    return {cat for cat, keywords in challenge_categories.items() if types & set(keywords)}


# -----------------------------
# Extract category sets per article, measure and challenge
# -----------------------------
article_sets = []  # one set per article
measure_sets = []  # one set per measure with >= 1 categorised challenge
challenge_sets = []  # one set per categorised challenge
financial_challenges = []  # category sets of challenges with financial wording
articles_with_financial = 0

for _, row in df.iterrows():
    try:
        measures = json.loads(row["Adaptation Measures & Challenges"])
    except (json.JSONDecodeError, TypeError):
        article_sets.append(set())
        continue

    article = set()
    has_financial = False
    for m in measures:
        measure = set()
        for c in m.get("challenges", []):
            if not isinstance(c, dict):
                continue
            text = str(c.get("challenge", ""))
            if FINANCIAL_PATTERN.search(text):
                has_financial = True
            cats = categorise(c.get("type", []))
            if not cats:
                continue
            challenge_sets.append(cats)
            measure |= cats
            if FINANCIAL_PATTERN.search(text):
                financial_challenges.append(cats)
        if measure:
            measure_sets.append(measure)
            article |= measure
    article_sets.append(article)
    articles_with_financial += has_financial

article_sets_nonempty = [s for s in article_sets if s]


# -----------------------------
# Pairwise association strength and significance
# -----------------------------
def benjamini_hochberg(p):
    p = np.asarray(p, dtype=float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order] * m / np.arange(1, m + 1)
    q = np.empty(m)
    q[order] = np.minimum.accumulate(ranked[::-1])[::-1]
    return np.minimum(q, 1)


def pairwise_association(sets):
    sets = [s for s in sets if s]
    N = len(sets)
    n = {c: sum(c in s for s in sets) for c in CATS}
    rows = []
    for a, b in itertools.combinations(CATS, 2):
        joint = sum((a in s) and (b in s) for s in sets)
        expected = n[a] * n[b] / N
        table = np.array(
            [[joint, n[a] - joint], [n[b] - joint, N - n[a] - n[b] + joint]]
        )
        p = chi2_contingency(table)[1]
        rows.append(
            dict(
                cat_1=a,
                cat_2=b,
                n_1=n[a],
                n_2=n[b],
                joint=joint,
                expected=round(expected, 1),
                assoc=joint / expected if expected else np.nan,
                p=p,
            )
        )
    result = pd.DataFrame(rows)
    result["q_BH"] = benjamini_hochberg(result["p"])
    return N, n, result


# -----------------------------
# Summary statistics
# -----------------------------
k_article = np.array([len(s) for s in article_sets_nonempty])
k_measure = np.array([len(s) for s in measure_sets])
k_challenge = np.array([len(s) for s in challenge_sets])

print(f"Articles (Year > 2010): {len(df)}; with >= 1 categorised challenge: {len(k_article)}")
for t in [2, 3, 4]:
    print(f"  >= {t} challenge categories: {(k_article >= t).sum()} ({(k_article >= t).mean() * 100:.1f}%)")
print(f"  median categories per article: {np.median(k_article):.0f}")
print(
    f"Measures with >= 1 challenge: {len(k_measure)}; >= 2 categories: "
    f"{(k_measure >= 2).sum()} ({(k_measure >= 2).mean() * 100:.1f}%)"
)
print(
    f"Challenges: {len(k_challenge)}; coded with >= 2 categories: "
    f"{(k_challenge >= 2).sum()} ({(k_challenge >= 2).mean() * 100:.1f}%)"
)

pair_counts = collections.Counter(
    pair
    for s in challenge_sets
    if len(s) >= 2
    for pair in itertools.combinations(sorted(s), 2)
)
pd.DataFrame(
    [dict(cat_1=a, cat_2=b, n_challenges=v) for (a, b), v in pair_counts.most_common()]
).to_csv("multi_coded_challenge_pairs.csv", index=False)
print("Most frequent category pairs within single challenges:")
for (a, b), v in pair_counts.most_common(5):
    print(f"  {a} + {b}: {v}")

# Financial wording
fin_counts = collections.Counter(c for s in financial_challenges for c in s)
n_fin = len(financial_challenges)
print(
    f"\nChallenges with financial wording: {n_fin} "
    f"({n_fin / len(challenge_sets) * 100:.1f}% of challenges), in "
    f"{articles_with_financial} of {len(df)} articles "
    f"({articles_with_financial / len(df) * 100:.0f}%)"
)
for c, v in fin_counts.most_common():
    print(f"  coded {c}: {v} ({v / n_fin * 100:.0f}%)")

# Pairwise tables
results = {}
for level, sets in [("article", article_sets), ("measure", measure_sets)]:
    N, n, table = pairwise_association(sets)
    results[level] = (N, n, table)
    table.assign(level=level, N=N).to_csv(
        f"challenge_cooccurrence_{level}_level.csv", index=False
    )
    print(f"\n=== {level}-level association strength (N = {N}) ===")
    print(
        table.sort_values("assoc", ascending=False)
        .round({"assoc": 2})
        .to_string(index=False)
    )

# -----------------------------
# Plot
# -----------------------------
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
                     "xtick.labelsize": 6.5, "ytick.labelsize": 6.5})
cmap = plt.get_cmap("PiYG")
norm = colors.LogNorm(vmin=0.5, vmax=2)

BAR_COLOR = "#8594b3"

# One figure, one GridSpec: panel (a) in the top third, panels (b) and (c)
# side by side in the bottom two thirds
fig = plt.figure(figsize=(7.2, 6.4))
gs = GridSpec(2, 2, figure=fig, height_ratios=[1, 2], width_ratios=[1, 1],
              left=0.17, right=0.86, top=0.94, bottom=0.14,
              hspace=0.55, wspace=0.85)

# (a) number of challenge categories per article, horizontal bars
ax0 = fig.add_subplot(gs[0, :])
values, counts = np.unique(k_article, return_counts=True)
ax0.barh(values, counts, color=BAR_COLOR, height=0.7)
ax0.set_yticks(values)
ax0.invert_yaxis()
ax0.set_ylabel("Challenge categories\nper article")
ax0.set_xlabel("Articles")
ax0.spines[["top", "right"]].set_visible(False)
for v, c in zip(values, counts):
    ax0.text(c + counts.max() * 0.01, v, f"{c}", va="center", ha="left", fontsize=6.5)
ax0.set_xlim(0, counts.max() * 1.08)
ax0.set_title(
    f"{(k_article >= 2).mean() * 100:.0f}% of articles report ≥2 challenge categories "
    f"(N = {len(k_article):,} articles)",
    loc="left",
)

# (b, c) lower-triangle association heatmaps
heat_axes = []
for j, (level, title) in enumerate(
    [("article", "Same article"), ("measure", "Same measure")]
):
    ax = fig.add_subplot(gs[1, j])
    heat_axes.append(ax)
    N, n, table = results[level]
    M = np.full((7, 7), np.nan)
    Q = np.full((7, 7), np.nan)
    for _, row in table.iterrows():
        a, b = CATS.index(row.cat_1), CATS.index(row.cat_2)
        i, jj = max(a, b), min(a, b)
        M[i, jj] = row.assoc
        Q[i, jj] = row.q_BH
    shown = np.clip(np.where(M <= 0, 0.5, M), 0.5, 2)
    im = ax.imshow(np.ma.masked_invalid(shown), cmap=cmap, norm=norm, aspect="equal")
    for i in range(7):
        for jj in range(7):
            if np.isfinite(M[i, jj]):
                dark = shown[i, jj] < 0.62 or shown[i, jj] > 1.6
                ax.text(
                    jj, i,
                    f"{M[i, jj]:.2f}" + ("*" if Q[i, jj] < 0.05 else ""),
                    ha="center", va="center", fontsize=6.5,
                    color="white" if dark else "black",
                )
    tick_labels = [LABELS[c] for c in CATS]
    ax.set_xticks(range(6))
    ax.set_xticklabels(tick_labels[:6], rotation=50, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(1, 7))
    # (b) and (c) share their rows, so only (b) carries the row labels
    ax.set_yticklabels(tick_labels[1:] if j == 0 else [])
    ax.set_xlim(-0.5, 5.5)
    ax.set_ylim(6.5, 0.5)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(f"{title}\n(N = {N:,} {level}s)", loc="left")

# Size and place (b) and (c) from the width of panel (a): (b), with its tick
# labels, starts at the left edge of (a); the colour bar's labels end at the
# right edge of (a); (b) and (c) get the same size, with square cells, and a
# fixed gap between them; both hang from the top of the bottom two thirds.
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
to_fig = fig.transFigure.inverted()
a_full = ax0.get_tightbbox(renderer).transformed(to_fig)
cbar_w, cbar_pad, cbar_label = 0.012, 0.015, 0.075  # colour bar, its gap, its labels
gap_bc = 0.05                                         # gap between (b) and (c)
label_w = []
for ax in heat_axes:
    box = ax.get_position()
    tight = ax.get_tightbbox(renderer).transformed(to_fig)
    label_w.append(max(box.x0 - tight.x0, 0))  # room taken by tick labels on the left
fig_w, fig_h = fig.get_size_inches()
w = (a_full.x1 - a_full.x0 - sum(label_w) - gap_bc
     - cbar_pad - cbar_w - cbar_label) / 2
h = w * fig_w / fig_h                    # square in inches, so cells stay square
top = gs[1, 0].get_position(fig).y1
x = a_full.x0
for ax, lw in zip(heat_axes, label_w):
    ax.set_position([x + lw, top - h, w, h])
    x = x + lw + w + gap_bc
heat_box = heat_axes[1].get_position()
cax = fig.add_axes([heat_box.x1 + cbar_pad, heat_box.y0, cbar_w, heat_box.height])
cbar = fig.colorbar(im, cax=cax)
cbar.set_ticks([0.5, 1, 2])
cbar.set_ticklabels(["≤0.5", "1", "2"])
cbar.minorticks_off()
cbar.set_label("Association strength")
cbar.outline.set_visible(False)

# Panel letters: (a) above its title; (b) and (c) on one common line above
# the taller of their titles; all at the left edge of their panel
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
a_box = ax0.get_tightbbox(renderer).transformed(to_fig)
bc_boxes = [ax.get_tightbbox(renderer).transformed(to_fig) for ax in heat_axes]
fig.text(a_box.x0, a_box.y1 + 0.012, "a", fontweight="bold", fontsize=9,
         ha="left", va="bottom")
bc_y = max(b.y1 for b in bc_boxes) + 0.012
for box, letter in zip(bc_boxes, ["b", "c"]):
    fig.text(box.x0, bc_y, letter, fontweight="bold", fontsize=9,
             ha="left", va="bottom")

# Asterisk: Benjamini-Hochberg-adjusted q < 0.05 across the 21 category pairs
plt.savefig("Challenge vs Challenge Heatmap_associations.svg", bbox_inches="tight")
plt.show()
