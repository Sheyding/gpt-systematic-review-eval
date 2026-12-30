"""
Inter-rater reliability among the seven human reviewers on the ten validation papers.

Reproduces the statistics of Supplementary Table ST2 (sheet 'Table SX' of the output; formatted
for the Supplement by make_supplementary_table_ST2.py) and the supporting numbers quoted in the
reply to Reviewer 2, Comment 3 (npj Urban Sustainability revision, Nayak et al.).

Input
    Sheet 'Coded answers' of 'Inter-rater_reliability_human_reviewers.xlsx' (built by build_coded_answers.py)
    (one row per paper x question x reviewer). Column 'Coded value' holds the category;
    multi-category answers are separated by ';'. '(not codable)' marks answers outside the
    response scheme, '(none)' marks an empty answer to a multi-category question.

Statistics
    - Fleiss' kappa (Fleiss 1971), Gwet's AC1 (Gwet 2008), Krippendorff's alpha (Krippendorff 2004).
    - Single-category questions: '(not codable)' is treated as missing; alpha uses the nominal distance.
    - Multi-category questions: kappa and AC1 are computed for each category (reported vs not
      reported) and averaged over categories; alpha uses the MASI distance (Passonneau 2006);
      '(none)' is an empty set and '(not codable)' is treated as missing. Observed agreement is the mean pairwise Jaccard similarity.
    - 95% confidence intervals: bias-corrected and accelerated (BCa) bootstrap (Efron 1987),
      resampling the ten papers, 5000 draws, fixed seed. Plain percentile intervals are biased
      downward here, because resampling ten papers with replacement leaves fewer distinct papers,
      which lowers the expected disagreement and hence kappa and alpha.

Output
    Console printout and 'irr_results.xlsx' (same folder as the input) with three sheets:
    'Table SX', 'Per-category kappa', 'Reviewer coverage'.

Usage
    uv run python irr_human_reviewers.py ["path/to/Inter-rater_reliability_human_reviewers.xlsx"]
    Requires pandas, numpy, scipy, openpyxl. Close the workbook in Excel before running.
"""
import itertools
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

warnings.filterwarnings('ignore', category=RuntimeWarning)

N_BOOT = 5000
SEED = 2026
MISSING = {'(not codable)', 'nan', 'None', ''}

# (question in 'Coded answers', label in Table SX, group in Table SX)
SINGLE = [
    ('Research method', 'Research method', 'short'),
    ('Type of case study analysis (3 categories)', 'Type of case study analysis', 'short'),
    ('Type of case study analysis (single vs multiple)', '  collapsed: single vs multiple', 'short'),
    ('Geographic location (country)', 'Geographic location (country)', 'short'),
    ('Population (size class)', 'Population (size class)', 'short'),
    ('Sustainability mentioned', 'Sustainability mentioned', 'short'),
    ('Climate change mentioned', 'Climate change mentioned', 'short'),
    ('Circularity of water (explicit/implicit/no)', 'Circularity of water', 'short'),
    ('Circularity of water (mentioned vs no)', '  collapsed: mentioned vs not', 'short'),
]
MULTI = [
    ('Type of methodology', 'Type of methodology', 'short'),
    ('Natural hazards', 'Natural hazards', 'descriptive'),
    ('Urban problems', 'Urban development constraints (Table 1)', 'descriptive'),
    ('Adaptation measures', 'CCA measures (Table 2)', 'descriptive'),
    ('Adaptation challenges', 'CCA challenges (Table 3)', 'descriptive'),
]
ROW_ORDER = ['Research method', 'Type of methodology', 'Type of case study analysis',
             '  collapsed: single vs multiple', 'Geographic location (country)',
             'Population (size class)', 'Sustainability mentioned', 'Climate change mentioned',
             'Circularity of water', '  collapsed: mentioned vs not', 'Natural hazards',
             'Urban development constraints (Table 1)', 'CCA measures (Table 2)',
             'CCA challenges (Table 3)']


# ---------------------------------------------------------------- coefficients
def _keep(tab):
    """Drop subjects with fewer than two ratings; return table and ratings per subject."""
    n = tab.sum(1)
    return tab[n >= 2], n[n >= 2]


def observed_agreement(tab):
    tab, n = _keep(tab)
    return (((tab * (tab - 1)).sum(1)) / (n * (n - 1))).mean()


def fleiss_kappa(tab):
    """tab: subjects x categories count table (number of raters may vary per subject)."""
    pa = observed_agreement(tab)
    tab, _ = _keep(tab)
    p = tab.sum(0) / tab.sum()
    pe = (p ** 2).sum()
    return np.nan if pe >= 1 - 1e-12 else (pa - pe) / (1 - pe)


def gwet_ac1(tab):
    pa = observed_agreement(tab)
    tab, n = _keep(tab)
    pi = (tab / n[:, None]).mean(0)
    pe = (pi * (1 - pi)).sum() / (tab.shape[1] - 1)
    return (pa - pe) / (1 - pe)


def nominal(a, b):
    return float(a != b)


def masi(a, b):
    """MASI distance between two sets (Passonneau 2006)."""
    if not a and not b:
        return 0.0
    jaccard = len(a & b) / len(a | b)
    if a == b:
        m = 1.0
    elif a <= b or b <= a:
        m = 0.67
    elif a & b:
        m = 0.33
    else:
        m = 0.0
    return 1 - jaccard * m


def make_alpha(units, dist):
    """Return f(idx) = Krippendorff's alpha over the papers in idx (duplicates allowed)."""
    flat = [v for u in units for v in u]
    ids, c = [], 0
    for u in units:
        ids.append(np.arange(c, c + len(u)))
        c += len(u)
    d = np.array([[dist(a, b) for b in flat] for a in flat])

    def alpha(idx):
        inst = np.concatenate([ids[i] for i in idx])
        n = len(inst)
        d_o = sum(d[np.ix_(ids[i], ids[i])].sum() / (len(ids[i]) - 1)
                  for i in idx if len(ids[i]) > 1) / n
        d_e = d[np.ix_(inst, inst)].sum() / (n * (n - 1))
        return np.nan if d_e == 0 else 1 - d_o / d_e
    return alpha


def bca_ci(stat, n_units, rng):
    """Point estimate and 95% BCa bootstrap interval for stat(idx), resampling units."""
    full = np.arange(n_units)
    theta = stat(full)
    boot = np.array([stat(rng.integers(0, n_units, n_units)) for _ in range(N_BOOT)], float)
    boot = boot[~np.isnan(boot)]
    if np.allclose(boot, theta):
        return theta, theta, theta
    z0 = norm.ppf(np.clip((boot < theta).mean() + 0.5 * (boot == theta).mean(), 1e-6, 1 - 1e-6))
    jack = np.array([stat(np.delete(full, i)) for i in range(n_units)], float)
    jack = jack[~np.isnan(jack)]
    dev = jack.mean() - jack
    acc = (dev ** 3).sum() / (6 * ((dev ** 2).sum()) ** 1.5) if (dev ** 2).sum() > 0 else 0.0
    lo, hi = (norm.cdf(z0 + (z0 + z) / (1 - acc * (z0 + z))) for z in norm.ppf([0.025, 0.975]))
    return theta, *np.percentile(boot, [100 * lo, 100 * hi])


def to_set(v):
    if v in MISSING or v == '(none)':
        return frozenset()
    return frozenset(x.strip() for x in v.split(';') if x.strip())


# ---------------------------------------------------------------- analysis
def main(xlsx):
    df = pd.read_excel(xlsx, sheet_name='Coded answers')
    df['Coded value'] = df['Coded value'].astype(str).str.strip()
    papers = sorted(df['Paper ID'].unique())
    n_pap = len(papers)
    rng = np.random.default_rng(SEED)
    rows, percat, coverage = [], [], []

    for q, label, group in SINGLE:
        s = df[(df.Question == q) & ~df['Coded value'].isin(MISSING)]
        cats = sorted(s['Coded value'].unique())
        units = [s.loc[s['Paper ID'] == p, 'Coded value'].tolist() for p in papers]
        tab = np.array([[u.count(c) for c in cats] for u in units])
        k = bca_ci(lambda i: fleiss_kappa(tab[i]), n_pap, rng)
        a1 = bca_ci(lambda i: gwet_ac1(tab[i]), n_pap, rng)
        al = bca_ci(make_alpha(units, nominal), n_pap, rng)
        rows.append(dict(label=label, group=group, fmt='single', K=len(cats),
                         agree=observed_agreement(tab), k=k, ac1=a1, alpha=al,
                         unanimous=sum(len(set(u)) == 1 for u in units),
                         missing=len(df[df.Question == q]) - len(s),
                         share=dict(zip(cats, (tab.sum(0) / tab.sum()).round(2)))))

    for q, label, group in MULTI:
        s = df[(df.Question == q) & ~df['Coded value'].isin(MISSING)]
        units = [[to_set(v) for v in s.loc[s['Paper ID'] == p, 'Coded value']] for p in papers]
        cats = sorted({c for u in units for v in u for c in v})
        # papers x categories x (reported, not reported)
        t = np.array([[[sum(c in v for v in u), sum(c not in v for v in u)] for c in cats]
                      for u in units])
        jac = np.mean([len(a & b) / len(a | b) if a | b else 1.0
                       for u in units for a, b in itertools.combinations(u, 2)])
        k = bca_ci(lambda i: np.nanmean([fleiss_kappa(t[i][:, j]) for j in range(len(cats))]),
                   n_pap, rng)
        a1 = bca_ci(lambda i: np.nanmean([gwet_ac1(t[i][:, j]) for j in range(len(cats))]),
                    n_pap, rng)
        al = bca_ci(make_alpha(units, masi), n_pap, rng)
        rows.append(dict(label=label, group=group, fmt='multiple', K=len(cats), agree=jac,
                         k=k, ac1=a1, alpha=al,
                         unanimous=sum(len(set(u)) == 1 for u in units),
                         missing=len(df[df.Question == q]) - len(s)))
        for j, c in enumerate(cats):
            percat.append(dict(question=label, category=c,
                               share_reported=t[:, j, 0].sum() / t[:, j].sum(),
                               fleiss_kappa=fleiss_kappa(t[:, j]), gwet_ac1=gwet_ac1(t[:, j])))
        # how much of what the other six reported does each reviewer report?
        reviewers = s.Reviewer.unique()
        for r in reviewers:
            rec, ncat = [], []
            for p in papers:
                g = s[s['Paper ID'] == p]
                if not (g.Reviewer == r).any():
                    continue
                own = to_set(g.loc[g.Reviewer == r, 'Coded value'].iloc[0])
                others = frozenset().union(*[to_set(v) for v in g.loc[g.Reviewer != r, 'Coded value']])
                ncat.append(len(own))
                if others:
                    rec.append(len(own & others) / len(others))
            ans = s.loc[s.Reviewer == r, 'Original answer'].astype(str).str.len()
            coverage.append(dict(question=label, reviewer=r, mean_categories_per_paper=np.mean(ncat),
                                 share_of_others_categories_recorded=np.mean(rec),
                                 median_answer_length_characters=ans.median()))

    table = pd.DataFrame(rows).set_index('label').loc[ROW_ORDER].reset_index()
    percat, coverage = pd.DataFrame(percat), pd.DataFrame(coverage)

    # ---------------------------------------------------------------- report
    fmt = lambda x: f'{x:.2f}'.replace('-0.00', '0.00')
    ci = lambda t: f'{fmt(t[0])} [{fmt(t[1])}, {fmt(t[2])}]'
    out = pd.DataFrame({
        'Question': table.label,
        'Group': table.group.map({'short': 'short-answer (majority vote)',
                                  'descriptive': 'descriptive (union)'}),
        'Answer format': [f'{f} (K = {k})' if f == 'multiple' else f
                          for f, k in zip(table.fmt, table.K)],
        'Observed agreement (%)': (table.agree * 100).round(0).astype(int),
        "Fleiss' kappa [95% CI]": table.k.map(ci),
        "Gwet's AC1 [95% CI]": table.ac1.map(ci),
        "Krippendorff's alpha [95% CI]": table.alpha.map(ci),
        'Unanimous papers (of 10)': table.unanimous,
        'Missing answers (of 70)': table.missing,
    })
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 20)
    print('Table SX\n', out.to_string(index=False), sep='')
    print('\nShare of answers per category (single-category questions)')
    for _, r in table[table.fmt == 'single'].iterrows():
        print(f'  {r.label.strip()}: {r.share}')
    print('\nPer-category Fleiss kappa (multi-category questions)')
    print(percat.round(2).to_string(index=False))
    cov = coverage.groupby('question').agg(
        categories_per_paper_min=('mean_categories_per_paper', 'min'),
        categories_per_paper_max=('mean_categories_per_paper', 'max'),
        share_of_others_recorded_mean=('share_of_others_categories_recorded', 'mean'),
        answer_length_median_min=('median_answer_length_characters', 'min'),
        answer_length_median_max=('median_answer_length_characters', 'max'))
    print('\nReviewer coverage (min/max across the seven reviewers)')
    print(cov.round(2).to_string())

    out_path = Path(xlsx).with_name('irr_results.xlsx')
    with pd.ExcelWriter(out_path) as xw:
        out.to_excel(xw, sheet_name='Table SX', index=False)
        percat.round(3).to_excel(xw, sheet_name='Per-category kappa', index=False)
        coverage.round(3).to_excel(xw, sheet_name='Reviewer coverage', index=False)
    print(f'\nWritten: {out_path}')
    return out, percat, coverage


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else \
        Path(__file__).with_name('Inter-rater_reliability_human_reviewers.xlsx')
    try:
        main(path)
    except PermissionError:
        sys.exit(f'Cannot read {path}: close the workbook in Excel (or pause OneDrive sync) and retry.')
