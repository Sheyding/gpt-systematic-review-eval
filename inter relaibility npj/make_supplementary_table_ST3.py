"""
Supplementary Table ST3: the coding rules that assign the reviewers' free-text answers to categories.

Builds the table for the Supplement (Word and Excel) directly from coding_rules.py, so the table and the rules
that produced Supplementary Table ST2 cannot drift apart.

Usage (from this folder)
    uv run python make_supplementary_table_ST3.py

Output
    Supplementary_Table_ST3.docx, Supplementary_Table_ST3.xlsx
"""
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Cm, Pt

import coding_rules as cr

HERE = Path(__file__).parent
TITLE = ('Supplementary Table ST3. Rules used to assign the seven reviewers\' answers to response categories '
         'before agreement was calculated (Supplementary Table ST2).')
NOTES = [
    'Matching ignores upper and lower case. Keywords are word stems: "drought" also matches "droughts" and '
    '"drought-prone". Alternatives are written with "|" or in brackets, optional characters with "?" '
    '(green ?roof matches "green roof" and "greenroof"). The exact patterns, including which keywords must start '
    'a word (so that "law" does not match "flaw"), are in coding_rules.py.',
    'Multi-category questions: an answer receives every category for which at least one keyword occurs. '
    'For adaptation measures, if the reviewer named categories of Table 2 themselves (e.g. "Structural/Physical '
    'adaptation: …"), only these named categories were coded, so that the reviewer\'s own classification is kept. '
    'An answer stating that the article reports nothing ("None", "not mentioned", "no adaptation mentioned"; '
    'shorter than 80 characters) was coded as an empty set.',
    'Answers that matched no rule were coded "not codable" and treated as missing (Supplementary Table ST2). '
    'All answers and their codes are in Inter-rater_reliability_human_reviewers.xlsx (sheet "Coded answers"); '
    'answers that could not be coded and long answers coded from keywords are listed in the sheet "Check list".',
]


def readable(pattern):
    """Regular expression -> keyword as printed in the table."""
    p = pattern.replace(r'\b', '').replace(r'\s*', ' ').replace(r'\s+', ' ').replace(r'\s?', ' ?')
    p = p.replace(r'\d', '#').replace('^', '').replace('(?:', '(').replace('[- ]?', ' ?').replace('[- ]', ' ')
    p = re.sub(r'\[(\w)\]\?', r'\1?', p)                 # infra[e]?structure -> infrae?structure
    m = re.search(r'\[(\w)(\w)\]', p)                   # sep[ae]rat -> separat|seperat
    if m:
        p = '|'.join(p[:m.start()] + ch + p[m.end():] for ch in m.groups())
    return p.strip()


def rows():
    out = []
    add = lambda q, c, rule: out.append({'Question': q, 'Category': c, 'Rule or keywords': rule})

    # single-category questions
    q = 'Research method'
    for cat, pats in cr.RESEARCH_METHOD['explicit']:
        add(q, cat, 'answer names it: ' + '; '.join(readable(p) for p in pats))
    for cat, pats in cr.RESEARCH_METHOD['fallback'].items():
        add(q, cat, 'otherwise, methods named (both kinds → mixed): ' + '; '.join(readable(p) for p in pats))
    q = 'Type of case study analysis'
    add(q, 'single', 'answer contains "single"')
    add(q, 'multiple, non-comparative', 'answer contains "non-comparative", or "multi" without "comparative"')
    add(q, 'multiple, comparative', 'answer contains "compar" (and not "non-comparative" or "single")')
    add(q, 'not codable (3 categories); multiple (collapsed)',
        'answer only gives a number of cities or cases ("two cities", "three sites")')
    q = 'Geographic location (country)'
    add(q, 'country, or combination of countries',
        'country names, their spelling variants and the case-study cities; text in brackets ignored. ' +
        '; '.join(f'{c}: {", ".join(readable(p) for p in pats)}' for c, pats in cr.COUNTRIES.items()))
    q = 'Population (size class)'
    add(q, ' | '.join(cr.POP_CLASSES),
        'every population figure in the answer is assigned to its class (figures in millions with "M", "Mio", '
        '"mil." or "million"; other figures as counts, with "." or "," as thousands separator); '
        'a range "a – b M" gives the smallest and the largest city; "just under 1 million" → <1 million; '
        'class names written by the reviewer are used as given; combinations of classes are one answer')
    add(q, cr.POP_NOT_REPORTED, '"not mentioned" or "not specified" and no figure')
    for q in ('Sustainability mentioned', 'Climate change mentioned'):
        add(q, 'yes', 'answer starts with "yes" or "implicit"')
        add(q, 'no', 'answer starts with "no"')
    q = 'Circularity of water'
    add(q, 'implicit', 'answer contains "implicit" (checked first: "yes, but implicit")')
    add(q, 'explicit', 'answer contains "explicit"')
    add(q, 'no', 'answer starts with "no"')
    add(q, 'not codable (3 categories); mentioned (collapsed)', 'any other non-empty answer (e.g. "Yes")')

    # multi-category questions
    names = {'Type of methodology': 'Type of methodology',
             'Natural hazards': 'Natural hazards',
             'Urban problems': 'Urban development constraints (Table 1)',
             'Adaptation measures': 'CCA measures (Table 2)',
             'Adaptation challenges': 'CCA challenges (Table 3)'}
    for q, (keywords, labels) in cr.MULTI.items():
        for cat, pats in keywords.items():
            add(names[q], cat, '; '.join(readable(p) for p in pats))
        if labels:
            for cat, pats in labels.items():
                add(names[q], cat + ' (named by reviewer)', '; '.join(readable(p) for p in pats))
    return pd.DataFrame(out)


def write_docx(table, out):
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = sec.page_height, sec.page_width
    for side in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sec, side, Cm(2))
    label, caption = TITLE.split('. ', 1)
    par = doc.add_paragraph()
    r = par.add_run(label + '. ')
    r.bold, r.font.size = True, Pt(10)
    par.add_run(caption).font.size = Pt(10)
    t = doc.add_table(rows=1, cols=3)
    t.style = 'Table Grid'
    t.autofit = False
    widths = [Cm(5.0), Cm(5.2), Cm(15.5)]
    for cell, text in zip(t.rows[0].cells, table.columns):
        run = cell.paragraphs[0].add_run(text)
        run.bold, run.font.size = True, Pt(8)
    previous = None
    for _, row in table.iterrows():
        cells = t.add_row().cells
        values = [row.Question if row.Question != previous else '', row.Category, row['Rule or keywords']]
        previous = row.Question
        for cell, v in zip(cells, values):
            cell.paragraphs[0].add_run(v).font.size = Pt(8)
    for col, w in zip(t.columns, widths):
        col.width = w
    for row in t.rows:
        for cell, w in zip(row.cells, widths):
            cell.width = w
    for note in NOTES:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.add_run(note).font.size = Pt(8)
    doc.save(out)


def main():
    table = rows()
    write_docx(table, HERE / 'Supplementary_Table_ST3.docx')
    with pd.ExcelWriter(HERE / 'Supplementary_Table_ST3.xlsx', engine='openpyxl') as xw:
        table.to_excel(xw, sheet_name='ST3', index=False, startrow=1)
        ws = xw.sheets['ST3']
        ws['A1'] = TITLE
        for col, width in zip('ABC', (40, 45, 120)):
            ws.column_dimensions[col].width = width
        for i, note in enumerate(NOTES):
            ws.cell(row=len(table) + 4 + i, column=1, value=note)
    print(f'Written: {HERE / "Supplementary_Table_ST3.docx"} ({len(table)} rows)')


if __name__ == '__main__':
    main()
