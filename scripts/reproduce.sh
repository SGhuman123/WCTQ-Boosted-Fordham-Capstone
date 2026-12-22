#!/usr/bin/env bash
# Run the WCTQ pipeline for one bank-quarter and score the output.
#
# From the repository root:
#   ./scripts/reproduce.sh JPM 2024Q3
#   ./scripts/reproduce.sh --mode b1 JPM 2024Q3
#   ./scripts/reproduce.sh --score-only JPM 2024Q3
#   ./scripts/reproduce.sh --dry-run JPM 2024Q3
#   ./scripts/reproduce.sh --frozen-heldout-run C 2026Q3
#
# Run this script from the repo root (or let it cd there). After the 29 Nov
# deck-path fix, Boosted decks are found from WCTQ_DATA_ROOT regardless of cwd.
# --from-data-folder is optional and only needed to match the frozen-run cwd.

set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: ./scripts/reproduce.sh [options] TICKER QUARTER

Run the pipeline for one bank-quarter and score it against the labels.

  TICKER QUARTER          e.g. JPM 2024Q3
  --mode b1|full          default: full (calls the LLM; costs money)
  --out-dir DIR           default: outputs/<TICKER>_<QUARTER>/repro
  --gold PATH             label file to score against
  --reviewed PATH         reviewed_matches CSV (optional)
  --score-only            skip the pipeline; only score existing output
  --dry-run               print the commands; do not run the pipeline or scorer
  --frozen-heldout-run    required for the ten held-out test banks
  --from-data-folder      optional: run the pipeline with cwd set to
                          WCTQ_DATA_ROOT (not required after the 29 Nov fix)
  -h, --help              show this help

Setup (once): Python 3.12, pip install -r wctq_pipeline/requirements.txt,
copy .env.example to .env, set WCTQ_DATA_ROOT and (for --mode full)
ANTHROPIC_API_KEY. Never commit .env.

A full run costs on the order of a few dollars per bank. --mode b1 needs no
API key. This script never prints secret values.
USAGE
}

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Load repo-root .env if present (WCTQ_DATA_ROOT, ANTHROPIC_API_KEY).
# Values already in the environment take precedence.
if [[ -f "$REPO/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$REPO/.env"
  set +a
fi

MODE="full"
SCORE_ONLY=0
DRY_RUN=0
FROZEN=0
FROM_DATA=0
OUT_DIR=""
GOLD=""
REVIEWED=""
TICKER=""
QUARTER=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --mode)
      MODE="${2:-}"
      shift 2
      ;;
    --out-dir)
      OUT_DIR="${2:-}"
      shift 2
      ;;
    --gold)
      GOLD="${2:-}"
      shift 2
      ;;
    --reviewed)
      REVIEWED="${2:-}"
      shift 2
      ;;
    --score-only)
      SCORE_ONLY=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --frozen-heldout-run)
      FROZEN=1
      shift
      ;;
    --from-data-folder)
      FROM_DATA=1
      shift
      ;;
    --)
      shift
      break
      ;;
    -*)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
    *)
      if [[ -z "$TICKER" ]]; then
        TICKER="$1"
      elif [[ -z "$QUARTER" ]]; then
        QUARTER="$1"
      else
        echo "Unexpected argument: $1" >&2
        usage >&2
        exit 2
      fi
      shift
      ;;
  esac
done

if [[ -z "$TICKER" || -z "$QUARTER" ]]; then
  usage >&2
  exit 2
fi

TICKER="$(printf '%s' "$TICKER" | tr '[:lower:]' '[:upper:]')"
QUARTER="$(printf '%s' "$QUARTER" | tr '[:lower:]' '[:upper:]')"
PAIR="${TICKER}_${QUARTER}"

if [[ "$MODE" != "b1" && "$MODE" != "full" ]]; then
  echo "--mode must be b1 or full, not: $MODE" >&2
  exit 2
fi

# Held-out test banks (wctq_pipeline/settings.py). Sealed unless the flag is set.
TEST_BANKS="C WFC MS STT NTRS PNC FITB RF CFG SCHW"
is_test_bank() {
  local t
  for t in $TEST_BANKS; do
    if [[ "$t" == "$TICKER" ]]; then
      return 0
    fi
  done
  return 1
}

if is_test_bank && [[ "$FROZEN" -eq 0 ]] && [[ "$SCORE_ONLY" -eq 0 ]]; then
  echo "$TICKER is a held-out test bank. The pipeline only runs on it with --frozen-heldout-run." >&2
  exit 2
fi

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "Python not found (${PY}). Set PYTHON to your interpreter (Python 3.12 recommended)." >&2
  exit 2
fi

if [[ -z "${WCTQ_DATA_ROOT:-}" ]]; then
  echo "Set WCTQ_DATA_ROOT to your copy of BoostedAI_bloomberg/wctq_banks (in .env or the environment)." >&2
  exit 2
fi
if [[ ! -d "$WCTQ_DATA_ROOT" ]]; then
  echo "WCTQ_DATA_ROOT is not a directory: $WCTQ_DATA_ROOT" >&2
  exit 2
fi

if [[ "$MODE" == "full" && "$SCORE_ONLY" -eq 0 && "$DRY_RUN" -eq 0 && -z "${ANTHROPIC_API_KEY:-}" ]]; then
  echo "ANTHROPIC_API_KEY is not set. Put it in .env or the environment, or use --mode b1 (no LLM)." >&2
  exit 2
fi

# Keep repro output out of the shared default folder so a rerun does not
# overwrite a recorded run. Absolute path so the output stays in the repo
# even if the pipeline is started from another directory.
if [[ -z "$OUT_DIR" ]]; then
  OUT_DIR="$REPO/outputs/${PAIR}/repro"
elif [[ "$OUT_DIR" != /* ]]; then
  OUT_DIR="$REPO/$OUT_DIR"
fi

if [[ "$MODE" == "full" ]]; then
  SYSTEM_CSV="$OUT_DIR/system_changes.csv"
else
  SYSTEM_CSV="$OUT_DIR/b1_changes.csv"
fi

resolve_existing() {
  local p="$1"
  if [[ "$p" == /* ]]; then
    printf '%s' "$p"
  else
    printf '%s' "$REPO/$p"
  fi
}

# Default gold: reconciled gold.csv, else the held-out label file named in
# docs/frozen_run_runbook.md. Never prints the file contents.
if [[ -z "$GOLD" ]]; then
  if [[ -f "$REPO/labels/${PAIR}/gold.csv" ]]; then
    GOLD="labels/${PAIR}/gold.csv"
  else
    case "$PAIR" in
      C_2026Q3|WFC_2026Q3|PNC_2026Q3|FITB_2026Q3) GOLD="labels/${PAIR}/james.csv" ;;
      MS_2026Q3|STT_2026Q3|NTRS_2026Q3|SCHW_2026Q3) GOLD="labels/${PAIR}/aryan.csv" ;;
      RF_2026Q3|CFG_2026Q3) GOLD="labels/${PAIR}/an.csv" ;;
    esac
  fi
fi

if [[ -n "$GOLD" ]]; then
  GOLD="$(resolve_existing "$GOLD")"
  if [[ ! -f "$GOLD" ]]; then
    echo "Gold / label file not found: $GOLD" >&2
    exit 2
  fi
fi

if [[ -n "$REVIEWED" ]]; then
  REVIEWED="$(resolve_existing "$REVIEWED")"
  if [[ ! -f "$REVIEWED" ]]; then
    echo "Reviewed-matches file not found: $REVIEWED" >&2
    exit 2
  fi
fi

SCORE_OUT="$OUT_DIR/scores.csv"

RUN_CMD=("$PY" -m wctq_pipeline.run_pair --ticker "$TICKER" --quarter "$QUARTER" --mode "$MODE" --out-dir "$OUT_DIR")
if [[ "$FROZEN" -eq 1 ]]; then
  RUN_CMD+=(--frozen-heldout-run)
fi

SCORE_CMD=("$PY" -m wctq_pipeline.evaluation.score --pair "$PAIR" --system "$SYSTEM_CSV" --out "$SCORE_OUT")
if [[ -n "$GOLD" ]]; then
  SCORE_CMD+=(--gold "$GOLD")
fi
if [[ -n "$REVIEWED" ]]; then
  SCORE_CMD+=(--reviewed "$REVIEWED")
fi

echo "Repository: $REPO"
echo "Data root:  $WCTQ_DATA_ROOT"
echo "Pair:       $PAIR"
echo "Mode:       $MODE"
echo "Out dir:    $OUT_DIR"
if [[ -n "$GOLD" ]]; then
  echo "Gold:       $GOLD"
else
  echo "Gold:       (none found; pass --gold to score)"
fi
if [[ -n "${ANTHROPIC_API_KEY:-}" ]]; then
  echo "API key:    set"
else
  echo "API key:    not set"
fi

if [[ "$MODE" == "full" && "$SCORE_ONLY" -eq 0 ]]; then
  echo
  echo "This will call the Anthropic API (--mode full). A typical bank costs a few dollars."
fi

echo
if [[ "$SCORE_ONLY" -eq 0 ]]; then
  if [[ "$FROM_DATA" -eq 1 ]]; then
    echo "Pipeline cwd: $WCTQ_DATA_ROOT  (PYTHONPATH=$REPO)"
  else
    echo "Pipeline cwd: $REPO"
  fi
  printf 'Pipeline command:'
  printf ' %q' "${RUN_CMD[@]}"
  printf '\n'
fi
if [[ -n "$GOLD" ]]; then
  echo "Score cwd: $REPO"
  printf 'Score command:'
  printf ' %q' "${SCORE_CMD[@]}"
  printf '\n'
fi

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo
  echo "Dry run only; nothing was executed."
  exit 0
fi

export PYTHONPATH="${REPO}${PYTHONPATH:+:$PYTHONPATH}"

if [[ "$SCORE_ONLY" -eq 0 ]]; then
  mkdir -p "$OUT_DIR"
  if [[ "$FROM_DATA" -eq 1 ]]; then
    (cd "$WCTQ_DATA_ROOT" && "${RUN_CMD[@]}")
  else
    (cd "$REPO" && "${RUN_CMD[@]}")
  fi
fi

if [[ -z "$GOLD" ]]; then
  echo "Skipping score: no gold or label file. Pass --gold PATH." >&2
  exit 0
fi
if [[ ! -f "$SYSTEM_CSV" ]]; then
  echo "Skipping score: system output not found: $SYSTEM_CSV" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"
(cd "$REPO" && "${SCORE_CMD[@]}")
