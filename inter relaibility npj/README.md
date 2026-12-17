# Inter-rater reliability of the human reference standard

Agreement among the seven human reviewers on the ten validation articles (reply to Reviewer 2, Comment 3).

| Step | Script | Input | Output |
|---|---|---|---|
| 1. Agreement statistics | `irr_human_reviewers.py` | `Copy of Inter-rater_reliability_human_reviewers.xlsx`, sheet `Coded answers` | `irr_results.xlsx` |
| 2. Supplementary Table ST2 | `make_supplementary_table_ST2.py` | `irr_results.xlsx` | `Supplementary_Table_ST2.docx`, `Supplementary_Table_ST2.xlsx` |
| 3. Supplementary Table ST3 (keyword dictionary) | not added yet | the dictionary that turns the reviewers' free-text answers into the `Coded value` column | |

Run from this folder with `uv`:

```
uv run python irr_human_reviewers.py "Copy of Inter-rater_reliability_human_reviewers.xlsx"
uv run python make_supplementary_table_ST2.py irr_results.xlsx
```

Step 2 copies every value from `irr_results.xlsx` and recomputes nothing, so rerun step 1 first whenever the coded answers change.

Not yet in the repository: the input workbook of step 1 and the keyword dictionary of step 3. Without them, step 1 cannot be rerun and the assignment of free-text answers to categories cannot be reproduced.
