"""
Supplementary Table ST2: agreement among the seven human reviewers on the ten validation articles.

Builds the formatted table for the Supplement (Word and Excel) from the 'Table SX' sheet that
irr_human_reviewers.py writes to irr_results.xlsx. No statistic is recomputed here: every value is
copied from that sheet, so run irr_human_reviewers.py first whenever the coded answers change.

Usage (from this folder)
    uv run python make_supplementary_table_ST2.py ["irr_results.xlsx"]

Output (same folder as the input)
    Supplementary_Table_ST2.docx   table with title and footnotes, ready to paste into the Supplement
    Supplementary_Table_ST2.xlsx   the same rows, for checking or reuse
"""
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from openpyxl.styles import Alignment, Font

TITLE = ('Supplementary Table ST2. Agreement among the seven human reviewers on the ten validation '
         'articles (70 answers per question).')

# label in irr_results.xlsx -> (label in ST2, footnote marks)
LABELS = {
    'Research method': ('Research method', ''),
    'Type of methodology': ('Type of methodology', 'e'),
    'Type of case study analysis': ('Type of case study analysis', 'e'),
    'collapsed: single vs multiple': ('collapsed: single vs multiple', ''),
    'Geographic location (country)': ('Geographic location (country)', 'f'),
    'Population (size class)': ('Population (size class)', 'f'),
    'Sustainability mentioned': ('Sustainability mentioned', ''),
    'Climate change mentioned': ('Climate change mentioned', ''),
    'Circularity of water': ('Circularity of water', 'e'),
    'collapsed: mentioned vs not': ('collapsed: mentioned vs not', ''),
    'Natural hazards': ('Natural hazards', ''),
    'Urban development constraints (Table 1)': ('Urban development constraints (Table 1)', 'e'),
    'CCA measures (Table 2)': ('CCA measures (Table 2)', ''),
    'CCA challenges (Table 3)': ('CCA challenges (Table 3)', 'e'),
}
GROUPS = {
    'short-answer (majority vote)': 'Multiple-choice questions, three of them binary (reference in the '
                                    'LLM validation: majority vote of the seven reviewers)',
    'descriptive (union)': 'Descriptive questions (reference in the LLM validation: union of the '
                           'answers of all seven reviewers)',
}
# (header text, footnote marks)
HEADER = [('Question', ''), ('Answer format', ''), ('Observed agreement (%)', 'a'),
          ("Fleiss' κ [95% CI]", 'b,d'), ("Gwet's AC1 [95% CI]", 'b,d'),
          ("Krippendorff's α [95% CI]", 'c,d'), ('Unanimous articles (of 10)', '')]
SOURCE_COLS = ['Answer format', 'Observed agreement (%)', "Fleiss' kappa [95% CI]",
               "Gwet's AC1 [95% CI]", "Krippendorff's alpha [95% CI]", 'Unanimous papers (of 10)']
FOOTNOTES = [
    ('a', 'Single-category questions: mean pairwise percentage agreement. Multi-category questions: '
          'mean pairwise Jaccard similarity of the reported category sets.'),
    ('b', 'Multi-category questions: κ and AC1 computed for each of the K categories (reported vs '
          'not reported) and averaged.'),
    ('c', 'Nominal distance for single-category questions; MASI distance for multi-category '
          'questions.'),
    ('d', '95% confidence intervals in brackets: bias-corrected and accelerated bootstrap, 5000 '
          'resamples of the ten articles. With ten articles the intervals are wide. Verbal labels '
          'used in the text follow Landis & Koch (1977): <0 poor, 0.00–0.20 slight, 0.21–0.40 fair, '
          '0.41–0.60 moderate, 0.61–0.80 substantial, >0.80 almost perfect.'),
    ('e', 'Answers outside the response scheme (Supplementary Table ST3) were treated as missing: {missing}. '
          '"Collapsed" rows merge response options to show where disagreement arises.'),
    ('f', 'Reported population binned into <1 million, 1–5 million, 5–10 million and ≥10 million. '
          'For multi-city or multi-country studies, the combination of classes or countries was '
          'treated as one answer.'),
    ('', 'Free-text answers were assigned to categories with the keyword dictionary in '
         'Supplementary Table ST3. For multi-category questions, an answer of "none" was treated '
         'as an empty set.'),
]


def load(path):
    xl = pd.ExcelFile(path)
    sheet = next(s for s in ('Supplementary Table ST2', 'Table SX') if s in xl.sheet_names)
    df = pd.read_excel(xl, sheet_name=sheet)
    df['key'] = df['Question'].str.strip()
    unknown = set(df.key) - set(LABELS)
    if unknown:
        sys.exit(f'Unexpected questions in {path}: {sorted(unknown)}')
    missing = df.set_index('key')['Missing answers (of 70)']
    keys = df.key.tolist()
    parts = []
    for i, (key, n) in enumerate(missing.items()):
        if n and not key.startswith('collapsed'):
            label = LABELS[key][0]
            text = f'{n} of 70 for {label if label[:2].isupper() else label[0].lower() + label[1:]}'
            if i + 1 < len(keys) and keys[i + 1].startswith('collapsed'):
                text += f' ({missing.iloc[i + 1]} of 70 in the collapsed version)'
            parts.append(text)
    notes = dict(FOOTNOTES)
    notes['e'] = notes['e'].format(missing='; '.join(parts) if parts else 'none')
    return df, [(m, notes[m]) for m, _ in FOOTNOTES]


def rows(df):
    """Yield ('group', text) and ('row', label, marks, collapsed, values) in table order."""
    group = None
    for _, r in df.iterrows():
        if r['Group'] != group:
            group = r['Group']
            yield 'group', GROUPS[group]
        label, marks = LABELS[r.key]
        fmt = r['Answer format']
        yield 'row', label, marks, r['Question'].startswith(' '), [
            fmt if fmt.startswith('multiple') else 'single', *[str(r[c]) for c in SOURCE_COLS[1:]]]


def add_text(par, text, marks='', size=8, bold=False, italic=False):
    run = par.add_run(text)
    run.font.size, run.bold, run.italic = Pt(size), bold, italic
    if marks:
        sup = par.add_run(marks)
        sup.font.size, sup.font.superscript, sup.bold, sup.italic = Pt(size), True, bold, italic


def write_docx(df, notes, out):
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = sec.page_height, sec.page_width
    for side in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sec, side, Cm(2))
    label, caption = TITLE.split('. ', 1)
    par = doc.add_paragraph()
    add_text(par, label + '. ', size=10, bold=True)
    add_text(par, caption, size=10)

    table = doc.add_table(rows=1, cols=len(HEADER))
    table.style = 'Table Grid'
    for cell, (text, marks) in zip(table.rows[0].cells, HEADER):
        add_text(cell.paragraphs[0], text, marks, bold=True)
    for item in rows(df):
        cells = table.add_row().cells
        if item[0] == 'group':
            merged = cells[0].merge(cells[-1])
            add_text(merged.paragraphs[0], item[1], italic=True)
            continue
        _, label, marks, collapsed, values = item
        par = cells[0].paragraphs[0]
        if collapsed:
            par.paragraph_format.left_indent = Cm(0.4)
        add_text(par, label, marks, italic=collapsed)
        for cell, v in zip(cells[1:], values):
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_text(cell.paragraphs[0], v, italic=collapsed)
    widths = [Cm(6.2), Cm(2.8), Cm(2.4), Cm(3.4), Cm(3.4), Cm(3.4), Cm(2.4)]
    table.autofit = False
    for col, w in zip(table.columns, widths):
        col.width = w
    for row in table.rows:
        for cell, w in zip(row.cells, widths):
            cell.width = w

    for mark, text in notes:
        par = doc.add_paragraph()
        par.paragraph_format.space_after = Pt(2)
        if mark:
            add_text(par, '', marks=mark, size=8)
            add_text(par, ' ' + text, size=8)
        else:
            add_text(par, text, size=8)
    doc.save(out)


def write_xlsx(df, notes, out):
    records = []
    for item in rows(df):
        if item[0] == 'group':
            records.append([item[1]] + [''] * (len(HEADER) - 1))
        else:
            _, label, marks, collapsed, values = item
            records.append([('    ' if collapsed else '') + label + (f' ({marks})' if marks else '')]
                           + values)
    head = [t + (f' ({m})' if m else '') for t, m in HEADER]
    table = pd.DataFrame(records, columns=head)
    with pd.ExcelWriter(out, engine='openpyxl') as xw:
        table.to_excel(xw, sheet_name='ST2', index=False, startrow=1)
        ws = xw.sheets['ST2']
        ws['A1'] = TITLE
        ws['A1'].font = Font(bold=True)
        for col, width in zip('ABCDEFG', (44, 18, 14, 20, 20, 22, 14)):
            ws.column_dimensions[col].width = width
        for cell in ws[2]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical='top')
        start = len(records) + 4
        for i, (mark, text) in enumerate(notes):
            ws.cell(row=start + i, column=1, value=(f'({mark}) ' if mark else '') + text)


def main(path):
    path = Path(path)
    df, notes = load(path)
    write_docx(df, notes, path.with_name('Supplementary_Table_ST2.docx'))
    write_xlsx(df, notes, path.with_name('Supplementary_Table_ST2.xlsx'))
    print(f'Written: {path.with_name("Supplementary_Table_ST2.docx")}')
    print(f'Written: {path.with_name("Supplementary_Table_ST2.xlsx")}')


if __name__ == '__main__':
    here = Path(__file__).parent
    default = here / 'irr_results.xlsx'
    if not default.exists():
        default = here / 'irr_results (1).xlsx'
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else default)
    except PermissionError:
        sys.exit('Cannot read or write the workbook: close it in Excel (or pause OneDrive sync) and retry.')
