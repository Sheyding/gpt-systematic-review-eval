# Inter-rater reliability of the human reference standard

Agreement among the seven human reviewers on the ten validation articles (reply to Reviewer 2, Comment 3).
Reviewers are pseudonymised as R1–R7.

| Step | Script | Input | Output |
|---|---|---|---|
| 1. Collect answers | `collect_reviewer_answers.py` | the seven `Blind_Evaluation_SLR_<name>.xlsx` workbooks and a name → R1–R7 mapping (both kept outside this public repository) | `reviewer_answers.csv` |
| 2. Code answers | `build_coded_answers.py` with the rules in `coding_rules.py` | `reviewer_answers.csv` | `Inter-rater_reliability_human_reviewers.xlsx` (sheets `Coded answers`, `Check list`) |
| 3. Agreement statistics | `irr_human_reviewers.py` | `Inter-rater_reliability_human_reviewers.xlsx` | `irr_results.xlsx` |
| 4. Supplementary Table ST2 | `make_supplementary_table_ST2.py` | `irr_results.xlsx` | `Supplementary_Table_ST2.docx`, `.xlsx` |
| 5. Supplementary Table ST3 | `make_supplementary_table_ST3.py` | `coding_rules.py` | `Supplementary_Table_ST3.docx`, `.xlsx` |

Run from this folder with `uv` (steps 2–5 need only the files in this repository):

```
uv run python build_coded_answers.py
uv run python irr_human_reviewers.py
uv run python make_supplementary_table_ST2.py irr_results.xlsx
uv run python make_supplementary_table_ST3.py
```

## Notes

- The coding rules were rebuilt in December 2026 because the original coding workbook was lost. They keep the
  original response categories (Tables 1–3 of the manuscript and the category lists of the earlier analysis);
  only the rules that assign answers to them are new. `irr_results (1).xlsx` holds the results of the original
  coding and is kept for comparison only.
- Answers that match no rule are coded `(not codable)` and treated as missing, for multi-category questions too
  (the original script counted them as "nothing reported").
- The sheet `Check list` lists the 110 answers that could not be coded or that are long and coded from keywords
  only. A manual check of these answers, followed by a rerun of steps 3 and 4, would make the coding final.
- The bootstrap uses a fixed seed, so step 3 gives identical results on every run (about 20 s).
