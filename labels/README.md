# Gold labels

One folder per bank-quarter, e.g. `JPM_2024Q3/`:

| File | Who | What |
|---|---|---|
| `james.csv`, `an.csv`, `aryan.csv` | each person | your own labels, made alone |
| `gold.csv` | all three | the reconciled answer key |
| `disagreements.md` | all three | each disagreement and how it was settled |

## How to label JPM Q3 2024 (by Saturday night)

1. Copy `change_record_template.csv` to `JPM_2024Q3/<yourname>.csv`.
2. Read the Q3 2024 release, financial supplement, deck, call transcript and 10-Q, comparing with Q2 2024, Q3 2023 and the pre-release consensus. Follow An's labeling guide (`labeling_guide_v1.md`) once it is out. The column meanings are in `docs/shared_formats.md`.
3. One row per material change. Set `source` to `human:<yourname>`. Record numbers exactly as printed, at the source's precision (`12.9` with `value_unit` `usd_bn`). Do not convert units or round.
4. Cite every change: doc_id from `inventory/doc_manifest.csv` plus page or table. The doc_ids for this pair are in `outputs/JPM_2024Q3/docs.json` once the pipeline has run (or ask James).
5. Label alone. Do not look at anyone else's file, the system brief or the B2 output before you finish. Aryan finishes his labels before reading the B2 output.

Check your file loads before Sunday:

```bash
python -c "from pathlib import Path; from wctq_pipeline.schemas.change_record import read_changes; print(len(read_changes(Path('labels/JPM_2024Q3/<yourname>.csv'))), 'rows OK')"
```

Agreement between two labelers (proposal 8.1 thresholds: F1 at least 0.7, kappa at least 0.6):

```bash
python -m wctq_pipeline.evaluation.score --agreement labels/JPM_2024Q3/james.csv labels/JPM_2024Q3/an.csv
```

Labels that quote call transcripts are licensed-derived. They belong in the private data repository, not in any public copy of this repository.
