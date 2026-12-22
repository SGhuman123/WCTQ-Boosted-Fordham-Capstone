# Frozen held-out run: step by step (planned Wednesday 25 November; run Tuesday 24 November 2026, 8:36–10:57 pm)

James runs everything on his machine; Aryan is on the call and checks the output and scores as they come in. Agreed 21 November; revised the same day with Aryan's review (parallel runs, explicit label files, one reviewed-matches file per run, B2 checks). Background: `docs/freeze_checklist.md` (freeze record, known deck-path issue).

**Rules for the day:** nothing in `wctq_pipeline/` changes. Fixes found during the run are written down in the table at the end, not applied. Nobody opens a test bank's output before its label file is on `main`.

**Timing:** a bank takes about 30 minutes, so runs go **five banks at a time** (about an hour per round of ten). Run 1, B1, B2 and repeats 2 and 3 fit in roughly four to five hours from 1 pm. If the API returns rate-limit errors (429), drop to three at a time (`-P 3`) and rerun only the banks that failed.

## 0. Set up the terminal (once)

```
export REPO="/Users/a65911/Desktop/Fordham/Sem 3 syllabus/Quantitative Asset Mgmt Capstone/Boosted AI/Github/Fordham-Capstone-BoostedAI"
export WCTQ_DATA_ROOT="/Users/a65911/Desktop/Fordham/Sem 3 syllabus/Quantitative Asset Mgmt Capstone/Boosted AI/Data/BoostedAI_bloomberg/wctq_banks"
set -a; . ~/.wctq.env; set +a          # Stuart's API key
export PY=~/miniconda3/envs/wctq/bin/python
export PYTHONPATH="$REPO"
cd "$REPO" && git checkout main && git pull

# Each test bank's label file, named explicitly (change RF/CFG if the backup labeled them)
gold() { case $1 in
  C|WFC|PNC|FITB)    echo "labels/$1_2026Q3/james.csv" ;;
  MS|STT|NTRS|SCHW)  echo "labels/$1_2026Q3/aryan.csv" ;;
  RF|CFG)            echo "labels/$1_2026Q3/an.csv" ;;
esac; }
```

`git pull` must bring in every label file (step 2). Nothing in `wctq_pipeline/` should change.

## 1. Nothing changed since the freeze

```
cd "$REPO" && $PY -m wctq_pipeline.freeze_manifest --check docs/freeze_manifest.json
```
**Must print:** `unchanged since the freeze`. If it prints `CHANGED: ...`, stop and find out why before running anything.

## 2. Every label file is on main and loads

```
cd "$REPO"
for T in C WFC MS STT NTRS PNC FITB RF CFG SCHW; do
  $PY -c "from pathlib import Path; from wctq_pipeline.schemas.change_record import read_changes; print('$T', '$(gold $T)', len(read_changes(Path('$(gold $T)'))), 'rows OK')"
done
```
**Must print ten lines ending `rows OK`.** A missing file stops that bank's run until its labels are pushed.

## 3. Decks are found (Aryan's check; from the data folder)

```
cd "$WCTQ_DATA_ROOT" && $PY -c "from wctq_pipeline.pipeline import docs; print(docs.find_documents('COF','2026Q3').get('deck'))"
```
**Must show** `COF_2026Q3_deck_boosted` and `'source': 'boosted'`. If it prints `None`, the command was not run from the data folder.

## 4. Run 1: the system on the ten test banks (from the data folder, five at a time)

```
cd "$WCTQ_DATA_ROOT"
printf '%s\n' C WFC MS STT NTRS PNC FITB RF CFG SCHW | xargs -P 5 -I{} sh -c \
  '"$PY" -m wctq_pipeline.run_pair --ticker {} --quarter 2026Q3 --mode full --frozen-heldout-run \
     --out-dir "$REPO/outputs/{}_2026Q3/run_1" > "$REPO/outputs/{}_2026Q3_run_1.log" 2>&1; echo "{} run_1 exit $?"'
```
About $46 at list price. Each bank prints `<T> run_1 exit 0`; its log ends with `done -> .../run_1`. Follow progress with `tail -f "$REPO"/outputs/*_run_1.log`.

**Check after run 1:**
```
cd "$REPO"; for T in C SCHW MS; do echo $T; grep -A3 '"deck"' outputs/${T}_2026Q3/run_1/docs.json; done
```
C and SCHW must show `"source": "boosted"`; MS has no deck (known limitation). Any bank with a non-zero exit goes in the table at the end; rerun only that bank.

## 5. Baselines (from the data folder)

**B1** (structured data only, $0):
```
cd "$WCTQ_DATA_ROOT"
for T in C WFC MS STT NTRS PNC FITB RF CFG SCHW; do
  $PY -m wctq_pipeline.run_pair --ticker $T --quarter 2026Q3 --mode b1 --frozen-heldout-run \
      --out-dir "$REPO/outputs/${T}_2026Q3/b1" 2>&1 | tee "$REPO/outputs/${T}_2026Q3_b1.log"
done
```
**B2** (plain prompt, about $1 a bank; Aryan's). Writes `outputs/<T>_2026Q3/b2_changes.csv` and `b2_input_manifest.json`:
```
cd "$WCTQ_DATA_ROOT"
printf '%s\n' C WFC MS STT NTRS PNC FITB RF CFG SCHW | xargs -P 5 -I{} sh -c \
  '"$PY" -m wctq_pipeline.baselines.b2 --ticker {} --quarter 2026Q3 --frozen-heldout-run > "$REPO/outputs/{}_2026Q3_b2.log" 2>&1; echo "{} b2 exit $?"'
```
**Check B2 read the decks:** C and SCHW's manifests must list a deck whose `doc_id` ends in `_deck_boosted`:
```
cd "$REPO"; for T in C SCHW; do $PY -c "import json; d=json.load(open('outputs/${T}_2026Q3/b2_input_manifest.json')); print('$T', [x.get('doc_id') for x in d['documents'] if x['doc_type']=='deck'], 'missing:', d['missing_documents'])"; done
```

## 6. Score run 1 against the labels (from the repo)

```
cd "$REPO"
for T in C WFC MS STT NTRS PNC FITB RF CFG SCHW; do
  $PY -m wctq_pipeline.evaluation.score --pair ${T}_2026Q3 --gold "$(gold $T)" \
      --system outputs/${T}_2026Q3/run_1/system_changes.csv \
      --system outputs/${T}_2026Q3/b1/b1_changes.csv \
      --system outputs/${T}_2026Q3/b2_changes.csv \
      --out outputs/${T}_2026Q3/scores_run_1.csv
done
```
**Hand-checked matches, one file per run** (the scorer identifies reviewed rows by file name, and every run's file is called `system_changes.csv`, so one shared file would carry run 1's decisions into runs 2 and 3). Aryan checks the rows marked `needs_review` (mostly call items described in other words) and records each as clear / plausible / rejected in `labels/<T>_2026Q3/reviewed_matches_run_1.csv`. Then rescore that bank with `--reviewed labels/${T}_2026Q3/reviewed_matches_run_1.csv`. Report automatic and reviewed recall side by side.

## 7. Repeats 2 and 3 (from the data folder)

Same as step 4 with `--repeat 2` (folder `run_2`, logs `_run_2.log`), then `--repeat 3` (`run_3`). Each repeat calls the model again rather than replaying run 1's cached answers: about $46 each. Score each as in step 6 with `--system outputs/${T}_2026Q3/run_N/system_changes.csv`, `--out .../scores_run_N.csv`, and its own `reviewed_matches_run_N.csv`.

## 8. Close

```
cd "$REPO" && $PY -m wctq_pipeline.freeze_manifest --check docs/freeze_manifest.json | tee outputs/freeze_check_after_run.txt
```
**Must still print** `unchanged since the freeze`. Add the day's spend to `docs/api_spend.md`. Commit the reviewed-matches files and a scores summary (counts only; `outputs/` itself stays off GitHub).

## Problems found during the run (record here; do not fix)

| Time | Bank | What happened | Effect |
|---|---|---|---|
| Tue 24 Nov | all | Run moved from Wednesday 25 to Tuesday 24 Nov (James and Aryan); all ten label files were on `main` and steps 1–3 passed before run 1 started at 8:36 pm ET | None on the method: labels were final before the run |
| 9:23 pm | all | Run 1 complete: ten banks, exit 0 (8:36–9:23 pm), $31.52 (327 calls). C and SCHW used Boosted decks; MS had no deck | As planned |
| 9:30 pm | all | **B1 produced no rows for any test bank.** The frozen XBRL file (`facts_first_reported.parquet`) was built on 13 Oct 2026, before the Q3 2026 10-Qs were filed (it holds 10 facts dated 2026-09-30 across all banks, against about 5,800 for 2026-06-30), and B1 takes current figures from XBRL | B1 cannot be scored out of sample; report as a limitation. Not fixed (frozen data). The system is unaffected: it takes Q3 figures from the documents |
| 9:28 pm | all | B2 complete for all ten banks (9:24–9:28 pm), $7.60. Its inputs listed Boosted decks for C (all three quarters) and SCHW (2026Q3; its 2026Q2 deck and supplements are absent from the data) | As planned |
| 10:10 pm | all | Repeat 2 complete (9:28–10:10 pm), exit 0 for all ten, $30.35, no answers reused from run 1's cache | As planned |
| 10:57 pm | all | Repeat 3 complete (10:10–10:57 pm), exit 0 for all ten, $30.94, no answers reused. Final `freeze_manifest --check`: unchanged since the freeze (`outputs/freeze_check_after_run.txt`) | Run finished on the frozen system |
