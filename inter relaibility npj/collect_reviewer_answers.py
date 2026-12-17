"""
Collect the seven reviewers' blind-evaluation workbooks into one long table, with reviewers pseudonymised.

Each workbook (one per reviewer, sheet 'Blind Review') has one row per validation article and one column
per question of the coding matrix. The output has one row per article x question x reviewer.

Usage
    uv run python collect_reviewer_answers.py FOLDER MAPPING.json
        FOLDER        folder with the seven 'Blind_Evaluation_SLR_<name>.xlsx' workbooks
        MAPPING.json  {"<name as in the file name>": "R1", ...}; keep it outside this public repository

Output
    reviewer_answers.csv  (columns: Paper ID, Reviewer, Question, Original answer)
"""
import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

PAPERS = ['38078915', '38075207', '38096217', '38092379', '38075373',
          '38075658', '38075668', '38062209', '38075652', '38075286']
# column index in the workbook -> question
COLUMNS = {4: 'Research method', 5: 'Type of methodology', 6: 'Type of case study analysis',
           7: 'Geographic location', 8: 'Population', 9: 'Natural hazards', 10: 'Urban problems',
           11: 'Sustainability mentioned', 12: 'Climate change mentioned', 13: 'Circularity of water',
           14: 'Adaptation measures', 15: 'Adaptation challenges'}


def main(folder, mapping_file):
    mapping = json.loads(Path(mapping_file).read_text(encoding='utf-8'))
    rows = []
    for f in sorted(Path(folder).glob('*Blind_Evaluation_SLR_*.xlsx')):
        name = re.search(r'SLR_(.+)\.xlsx$', f.name).group(1)
        ws = openpyxl.load_workbook(f, read_only=True, data_only=True)['Blind Review']
        header = [str(v) for v in next(ws.iter_rows(max_row=1, values_only=True))]
        assert header[4].startswith('Research Method') and header[15].startswith('Adaptation Challenge'), f
        for r in ws.iter_rows(min_row=2, values_only=True):
            pid = str(r[0]).strip().removesuffix('.0') if r[0] is not None else ''
            if pid not in PAPERS:
                continue
            for col, question in COLUMNS.items():
                answer = '' if r[col] is None else str(r[col]).strip()
                rows.append({'Paper ID': pid, 'Reviewer': mapping[name], 'Question': question,
                             'Original answer': answer})
    df = pd.DataFrame(rows)
    n = df.groupby('Reviewer')['Paper ID'].nunique()
    assert len(n) == 7 and (n == 10).all() and len(df) == 840, n
    out = Path(__file__).with_name('reviewer_answers.csv')
    df.sort_values(['Paper ID', 'Question', 'Reviewer']).to_csv(out, index=False, encoding='utf-8')
    print(f'Written: {out} ({len(df)} answers)')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
