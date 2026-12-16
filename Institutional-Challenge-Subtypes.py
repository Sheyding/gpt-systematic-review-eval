"""Subtypes of institutional CCA challenges (Supplementary Table SX).

Responds to Reviewer 2 (comment 5): which institutional barriers are most
relevant? Institutional challenges are the most frequent challenge category
(Fig. 3c, Fig. 4), so this script breaks them down into subtypes.

Method
------
1. Read export.csv and keep publications from 2011-2024 (Year > 2010, as in
   Fig. 3 and Heatmap-Challenge-vs-Challenge.py).
2. Take every challenge whose LLM-coded types include "institutional/policy".
3. Assign each challenge to one or more of nine subtypes by matching
   case-insensitive keyword patterns (SUBTYPES below) in the challenge text.
   A challenge can match several subtypes or none; unmatched challenges are
   reported as unassigned.
4. Count, per subtype, the challenges and the articles that report at least
   one such challenge.

Usage (from the repository root):
    uv run Institutional-Challenge-Subtypes.py

Outputs (repository root):
    Supplementary Table institutional challenge subtypes.png
    institutional_challenge_subtypes.csv      counts and shares per subtype
    institutional_challenges_classified.csv   every institutional challenge
                                              with its subtype flags
    institutional_subtype_keywords.json       the keyword patterns
"""

import json
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent

# -----------------------------
# Keyword patterns per subtype (regular expressions, matched in lower case)
# -----------------------------
SUBTYPES = {
    "Coordination & fragmented responsibility": (
        r"coordinat|fragment|silo|compartment|integrat|collaborat|cooperat|mandate|"
        r"responsibilit|jurisdiction|overlapp|cross-boundary|administrative boundar|"
        r"inter-?agency|inter-?departmental|multi-?level|layers of government|"
        r"between (?:different )?(?:agencies|departments|sectors|levels|institutions|"
        r"authorities|municipalities|government)|across (?:agencies|departments|sectors|"
        r"levels|institutions|authorities|municipalities|government|administrative)|"
        r"multiple (?:agencies|actors|stakeholders|institutions|authorities|departments)|"
        r"sectoral"
    ),
    "Funding & costs": (
        r"fund|financ|budget|\bcosts?\b|costly|money|invest|fiscal|subsid|tariff|pric|"
        r"revenue|\bfees?\b|afford|expens|monetar|payback|economic"
    ),
    "Staff, capacity & resources": (
        r"capacit|staff|expertise|skill|personnel|human resource|manpower|workforce|"
        r"training|(?<!water )(?<!natural )\bresources?\b"
    ),
    "Regulation, policy & enforcement": (
        r"regulat|\blaws?\b|legal|legislat|enforc|polic|standard|guideline|\bcodes?\b|"
        r"permit|\brules?\b|\brights\b|by-?law|compliance"
    ),
    "Land & spatial planning": (
        r"\bland|spatial|zoning|\bspace|property|propert|tenure|encroach|"
        r"informal (?:settlement|development|housing)"
    ),
    "Political will, leadership & short-termism": (
        r"politic|leader|commitment|priorit|short-?term|electoral|election|corrupt|"
        r"vested|continuity|turnover"
    ),
    "Participation & stakeholders": (
        r"participat|engag|stakeholder|communit|consult|trust|inclusi|"
        r"public involvement|citizen"
    ),
    "Information, data & monitoring": (
        r"\bdata\b|information|monitor|evaluat|knowledge|forecast|evidence"
    ),
    "Operation & maintenance": r"mainten|maintain|operat|upkeep|o&m",
}

# Short, readable keyword summary for the table (the full patterns are above).
KEYWORDS_SHORT = {
    "Funding & costs": "fund*, financ*, budget*, cost*, invest*, fiscal, subsid*, "
    "tariff*, pric*, revenue, fee*, afford*, expens*, economic",
    "Regulation, policy & enforcement": "regulat*, law*, legal*, legislat*, enforc*, "
    "polic*, standard*, guideline*, code*, permit*, rule*, rights, compliance",
    "Coordination & fragmented responsibility": "coordinat*, fragment*, silo*, "
    "integrat*, collaborat*, cooperat*, mandate*, responsibilit*, jurisdiction, "
    "overlapping, multi-level, between/across agencies, departments, sectors or levels",
    "Land & spatial planning": "land*, spatial, zoning, space, propert*, tenure, "
    "encroach*, informal settlement",
    "Staff, capacity & resources": "capacit*, staff*, expertise, skill*, personnel, "
    "human resources, manpower, training, resource(s)",
    "Operation & maintenance": "mainten*, maintain*, operat*, upkeep, O&M",
    "Information, data & monitoring": "data, information, monitor*, evaluat*, "
    "knowledge, forecast*, evidence",
    "Participation & stakeholders": "participat*, engag*, stakeholder*, communit*, "
    "consult*, trust, inclusi*, citizen*",
    "Political will, leadership & short-termism": "politic*, leader*, commitment, "
    "priorit*, short-term, election*, corrupt*, vested, continuity, turnover",
}

# One challenge per subtype, quoted as extracted, to illustrate the subtype.
EXAMPLES = {
    "Funding & costs": "inadequate funding and budgetary deficits",
    "Regulation, policy & enforcement": "problems in implementing and enforcing the law",
    "Coordination & fragmented responsibility": "lack of coordination between agencies",
    "Land & spatial planning": "ongoing encroachment of wetlands",
    "Staff, capacity & resources": "lack of dedicated staff to develop and enforce plans",
    "Operation & maintenance": "tariffs collected often do not cover operation and "
    "maintenance costs",
    "Information, data & monitoring": "lack of monitoring data",
    "Participation & stakeholders": "limited community participation",
    "Political will, leadership & short-termism": "lack of political will to remove "
    "unauthorized structures",
}


def load_institutional_challenges(path=ROOT / "export.csv"):
    """Return all challenges 2011-2024 and the institutional subset."""
    df = pd.read_csv(path)
    df = df[pd.to_numeric(df["Year"], errors="coerce") > 2010].reset_index(drop=True)
    rows = []
    for art, (year, cell) in enumerate(zip(df["Year"], df["Adaptation Measures & Challenges"])):
        for m in json.loads(cell) or []:
            for ch in m.get("challenges") or []:
                rows.append(
                    {
                        "article": art,
                        "year": int(year),
                        "challenge": ch.get("challenge", ""),
                        "challenge_types": "; ".join(ch.get("type") or []),
                        "measure_types": "; ".join(m.get("type") or []),
                    }
                )
    allch = pd.DataFrame(rows)
    inst = allch[
        allch["challenge_types"].str.split("; ").map(lambda t: "institutional/policy" in t)
    ].reset_index(drop=True)
    text = inst["challenge"].str.lower()
    for name, pattern in SUBTYPES.items():
        inst[name] = text.str.contains(pattern, regex=True)
    inst["n_subtypes"] = inst[list(SUBTYPES)].sum(axis=1)
    return allch, inst


def summarise(inst):
    n_ch = len(inst)
    n_art = inst["article"].nunique()
    out = pd.DataFrame(
        {
            "subtype": list(SUBTYPES),
            "n_institutional_challenges": [int(inst[s].sum()) for s in SUBTYPES],
            "n_articles": [inst.loc[inst[s], "article"].nunique() for s in SUBTYPES],
        }
    )
    out["percent_of_institutional_challenges"] = (
        100 * out["n_institutional_challenges"] / n_ch
    ).round(1)
    out["percent_of_articles_with_institutional_challenges"] = (
        100 * out["n_articles"] / n_art
    ).round(1)
    out = out.sort_values("n_institutional_challenges", ascending=False).reset_index(drop=True)
    return out[
        [
            "subtype",
            "n_institutional_challenges",
            "percent_of_institutional_challenges",
            "n_articles",
            "percent_of_articles_with_institutional_challenges",
        ]
    ]


def draw_table(summary, n_ch, n_art, n_all, pct_unassigned, pct_multi, pct_om_funding):
    """Draw the supplementary table as a figure (full page width, 7.2 in)."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8,
            "savefig.dpi": 400,
            "savefig.bbox": "tight",
        }
    )
    # Layout in inches on a 7.2-in-wide page: column left edges and wrap widths
    # (characters at 7 pt).
    W = 7.2
    cols = [
        ("Subtype", 0.00, 20),
        ("Keyword patterns (* = any ending)", 1.42, 40),
        ("Challenges,\nn (%)", 3.88, 12),
        ("Articles,\nn (%)", 4.68, 12),
        ("Example challenge", 5.40, 31),
    ]
    LINE = 7 * 1.3 / 72  # one 7-pt text line, in inches
    PAD = 0.05

    def wrap(s, w):
        return textwrap.wrap(s, w, break_on_hyphens=False) or [""]

    body = []
    for _, r in summary.iterrows():
        body.append(
            [
                wrap(r["subtype"], cols[0][2]),
                wrap(KEYWORDS_SHORT[r["subtype"]], cols[1][2]),
                [f"{r['n_institutional_challenges']:,} ({r['percent_of_institutional_challenges']:.1f})"],
                [f"{r['n_articles']} ({r['percent_of_articles_with_institutional_challenges']:.1f})"],
                wrap("\u201c" + EXAMPLES[r["subtype"]] + "\u201d", cols[4][2]),
            ]
        )
    note = (
        f"Institutional challenges: {n_ch:,} of {n_all:,} challenges "
        f"({100 * n_ch / n_all:.1f}%) in {n_art} articles. Each challenge was assigned to "
        f"every subtype whose keyword pattern occurs in its text, so shares do not sum to "
        f"100%: {pct_multi:.1f}% matched two or more subtypes and {pct_unassigned:.1f}% "
        f"matched none. Articles (%) = share of the {n_art} articles that report at least "
        f"one institutional challenge. {pct_om_funding:.0f}% of operation & maintenance "
        f"challenges also match funding & costs. Full regular expressions: "
        f"Institutional-Challenge-Subtypes.py and institutional_subtype_keywords.json."
    )
    note_lines = textwrap.wrap(note, 128)

    title_h, head_h = 0.30, 2 * 8 * 1.3 / 72 + 2 * PAD
    rows_h = [max(len(c) for c in cells) * LINE + 2 * PAD for cells in body]
    H = title_h + head_h + sum(rows_h) + 0.08 + len(note_lines) * LINE + 0.05
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, W)
    ax.set_ylim(-H, 0)

    ax.text(0, 0, "Supplementary Table SX. Subtypes of institutional CCA challenges, "
            "2011\u20132024", va="top", ha="left", fontsize=9)
    y = -title_h
    for head, x, _ in cols:
        ax.text(x, y - PAD, head, va="top", ha="left", fontsize=8, fontweight="bold",
                linespacing=1.15)
    y -= head_h
    ax.plot([0, W], [y, y], color="black", lw=0.8)
    for i, (cells, h) in enumerate(zip(body, rows_h)):
        if i % 2 == 0:
            ax.add_patch(plt.Rectangle((0, y - h), W, h, color="#F2F2F2", lw=0, zorder=0))
        for (head, x, _), lines in zip(cols, cells):
            ax.text(x, y - PAD, "\n".join(lines), va="top", ha="left", fontsize=7,
                    linespacing=1.3, style="italic" if head.startswith("Example") else "normal")
        y -= h
    ax.plot([0, W], [y, y], color="black", lw=0.8)
    ax.text(0, y - 0.08, "\n".join(note_lines), va="top", ha="left", fontsize=7,
            color="#404040", linespacing=1.3)
    return fig


def main(outdir=ROOT):
    outdir = Path(outdir)
    allch, inst = load_institutional_challenges()
    summary = summarise(inst)
    for s, ex in EXAMPLES.items():
        assert (inst.loc[inst[s], "challenge"].str.lower() == ex.lower()).any(), (s, ex)

    n_ch, n_art, n_all = len(inst), inst["article"].nunique(), len(allch)
    pct_unassigned = 100 * (inst["n_subtypes"] == 0).mean()
    pct_multi = 100 * (inst["n_subtypes"] >= 2).mean()
    om = inst["Operation & maintenance"]
    pct_om_funding = 100 * (om & inst["Funding & costs"]).sum() / om.sum()

    summary.to_csv(outdir / "institutional_challenge_subtypes.csv", index=False)
    inst.to_csv(outdir / "institutional_challenges_classified.csv", index=False)
    with open(outdir / "institutional_subtype_keywords.json", "w") as f:
        json.dump(SUBTYPES, f, indent=1)

    print(f"All challenges 2011-2024: {n_all}; institutional: {n_ch} in {n_art} articles")
    print(f"Unassigned: {pct_unassigned:.1f}%; two or more subtypes: {pct_multi:.1f}%")
    print(f"O&M challenges that also match funding: {pct_om_funding:.1f}%")
    print(summary.to_string(index=False))

    fig = draw_table(summary, n_ch, n_art, n_all, pct_unassigned, pct_multi, pct_om_funding)
    fig.savefig(outdir / "Supplementary Table institutional challenge subtypes.png")
    return fig


if __name__ == "__main__":
    main()
    plt.close("all")
