"""
Apply the coding rules (coding_rules.py, Supplementary Table ST3) to the reviewers' answers.

Input   reviewer_answers.csv  (from collect_reviewer_answers.py)
Output  Inter-rater_reliability_human_reviewers.xlsx with two sheets
          'Coded answers'  the input of irr_human_reviewers.py (Paper ID, Question, Reviewer, Original answer,
                           Coded value, Matched keywords, Check)
          'Check list'     the answers to look at by hand (see CHECK below)

CHECK marks an answer for a manual check when
  * it could not be coded, or
  * a multi-category answer was coded from keywords (not from category names the reviewer wrote) and is long
    (> 150 characters), where keyword matching is most likely to over- or under-code.

Usage
    uv run python build_coded_answers.py
"""
from pathlib import Path

import pandas as pd

import coding_rules as cr

HERE = Path(__file__).parent


def code(question, text):
    """Return a list of (question as used by irr_human_reviewers.py, coded value, matched keywords)."""
    if question in cr.MULTI:
        value, kw = cr.code_multi(question, text)
        return [(question, value, kw)]
    if question == 'Research method':
        return [(question, cr.code_research_method(text), '')]
    if question == 'Type of case study analysis':
        three, two = cr.code_case_study(text)
        return [('Type of case study analysis (3 categories)', three, ''),
                ('Type of case study analysis (single vs multiple)', two, '')]
    if question == 'Geographic location':
        return [('Geographic location (country)', cr.code_country(text), '')]
    if question == 'Population':
        return [('Population (size class)', cr.code_population(text), '')]
    if question in ('Sustainability mentioned', 'Climate change mentioned'):
        return [(question, cr.code_yes_no(text), '')]
    if question == 'Circularity of water':
        three, two = cr.code_circularity(text)
        return [('Circularity of water (explicit/implicit/no)', three, ''),
                ('Circularity of water (mentioned vs no)', two, '')]
    raise KeyError(question)


def main():
    answers = pd.read_csv(HERE / 'reviewer_answers.csv', dtype=str, keep_default_na=False)
    rows = []
    for _, a in answers.iterrows():
        for q, value, kw in code(a['Question'], a['Original answer']):
            check = ''
            if value == cr.NOT_CODABLE:
                check = 'not codable'
            elif (q in cr.MULTI and not kw.startswith('labels') and value != cr.NONE
                  and len(a['Original answer']) > 150):
                check = 'long answer coded from keywords'
            rows.append({'Paper ID': a['Paper ID'], 'Question': q, 'Reviewer': a['Reviewer'],
                         'Original answer': a['Original answer'], 'Coded value': value,
                         'Matched keywords': kw, 'Check': check})
    coded = pd.DataFrame(rows)
    out = HERE / 'Inter-rater_reliability_human_reviewers.xlsx'
    with pd.ExcelWriter(out, engine='openpyxl') as xw:
        coded.to_excel(xw, sheet_name='Coded answers', index=False)
        coded[coded.Check != ''].to_excel(xw, sheet_name='Check list', index=False)
    print(f'Written: {out}')
    print(coded.groupby('Question').apply(lambda g: (g['Coded value'] == cr.NOT_CODABLE).sum(),
                                          include_groups=False).rename('not codable').to_string())
    print('answers to check by hand:', (coded.Check != '').sum())


if __name__ == '__main__':
    main()
