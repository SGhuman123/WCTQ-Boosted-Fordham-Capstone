"""
Settings for the WCTQ pipeline (James, task 5.3).

Data location: the pipeline reads the 20-bank dataset through the same
WCTQ_DATA_ROOT environment variable the collection scripts already accept:

    export WCTQ_DATA_ROOT="/full/path/to/BoostedAI_bloomberg/wctq_banks"

No personal path is written in this file. API keys are never stored here;
the Anthropic SDK reads ANTHROPIC_API_KEY from the environment.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------- paths
if not os.environ.get("WCTQ_DATA_ROOT"):
    raise RuntimeError("Set WCTQ_DATA_ROOT to your copy of BoostedAI_bloomberg/wctq_banks "
                       "before running the pipeline.")
DATA_ROOT = Path(os.environ["WCTQ_DATA_ROOT"])

RAW = DATA_ROOT / "raw"
PUBLIC = RAW / "public"
RESTRICTED = RAW / "restricted"
REFERENCE = DATA_ROOT / "reference"
INVENTORY = DATA_ROOT / "inventory"

MANIFEST = INVENTORY / "doc_manifest.csv"
EXHIBIT_MAP = REFERENCE / "exhibit_map.csv"          # document-level roles (script 12)
CROSSWALK = REFERENCE / "id_crosswalk.csv"
XBRL_FIRST = PUBLIC / "xbrl" / "facts_first_reported.parquet"
IBES_EPS = RESTRICTED / "wrds" / "ibes_consensus.parquet"
IBES_OTHER = RESTRICTED / "wrds" / "ibes_consensus_other_adj.parquet"
TRANSCRIPTS = RESTRICTED / "transcripts"
# Transcript sources (folders under TRANSCRIPTS), most preferred first. A
# bank-quarter uses the first source that has it, so adding a source never
# changes the transcript (and chunk_ids, and label citations) of a quarter an
# earlier source already covers. hf_kurry: public dataset to 2025Q1;
# boosted: Stuart / Boosted.ai, Oct 2026 (data script 16). Folders not listed
# come last.
TRANSCRIPT_SOURCES = ["hf_kurry", "boosted"]

# Company presentation decks Stuart sent from Boosted.ai (script 17 logs the
# PDFs; script 18 converts them to text). Used as the pipeline "deck" only
# when no same-day EDGAR deck exists. Tracked as source=boosted.
BOOSTED_DECKS_LOG = INVENTORY / "boosted_decks_log.csv"
BOOSTED_DECKS_MANIFEST = INVENTORY / "boosted_decks_manifest.csv"
BOOSTED_DECKS_ORIGINAL = RESTRICTED / "boosted" / "original" / "decks"
BOOSTED_DECKS_TEXT = RESTRICTED / "boosted" / "decks_text"

# Bloomberg BEst consensus workbooks live under raw/restricted/bloomberg/.
# No personal path is hardcoded. The sealed TEST workbook is read only when
# the pipeline is run with --frozen-heldout-run (default off). Override its
# location with WCTQ_BLOOMBERG_TEST_PATH (absolute, or relative to DATA_ROOT)
# or its filename under that folder with WCTQ_BLOOMBERG_TEST_FILE.
BLOOMBERG_DEV_FILE = "bbg_q3_2026_consensus_2026-11-02.xlsx"
_DEFAULT_BLOOMBERG_TEST_FILE = "bbg_q3_2026_consensus_TEST_2026-11-02.xlsx"


def bloomberg_test_filename() -> str:
    return os.environ.get("WCTQ_BLOOMBERG_TEST_FILE", _DEFAULT_BLOOMBERG_TEST_FILE)


def _env_data_path(var: str) -> Path | None:
    raw = os.environ.get(var)
    if not raw:
        return None
    path = Path(raw)
    return path if path.is_absolute() else DATA_ROOT / path


def bloomberg_dev_path() -> Path:
    return _env_data_path("WCTQ_BLOOMBERG_DEV_PATH") or (RESTRICTED / "bloomberg" / BLOOMBERG_DEV_FILE)


def bloomberg_test_path() -> Path:
    return _env_data_path("WCTQ_BLOOMBERG_TEST_PATH") or (RESTRICTED / "bloomberg" / bloomberg_test_filename())


# Alias kept for callers that read the setting as a constant at import time.
# bloomberg_test_filename() / bloomberg_test_path() honour later env changes.
BLOOMBERG_TEST_FILE = bloomberg_test_filename()

PIPELINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PIPELINE_DIR.parent
PROMPTS = PIPELINE_DIR / "prompts"
CACHE = PIPELINE_DIR / "cache"            # LLM responses, keyed by input hash (not in git)
OUTPUTS = REPO_ROOT / "outputs"
LABELS = REPO_ROOT / "labels"

# An's concept map (task 4.3). Looked for under DATA_ROOT first, then in this
# repository's copy (where An committed it), then the interim map in config/.
CONCEPT_MAP = REFERENCE / "bank_concept_map.csv"
REPO_CONCEPT_MAP = REPO_ROOT / "BoostedAI_bloomberg" / "wctq_banks" / "reference" / "bank_concept_map.csv"
INTERIM_CONCEPT_MAP = PIPELINE_DIR / "config" / "interim_concept_map.csv"

# ---------------------------------------------------------------- banks
# Same lists as wctq_data_scripts/wctq_data/config.py (An owns the list).
DEV = ["JPM", "BAC", "GS", "BNY", "USB", "TFC", "MTB", "HBAN", "KEY", "COF"]
TEST = ["C", "WFC", "MS", "STT", "NTRS", "PNC", "FITB", "RF", "CFG", "SCHW"]
HELD_OUT_QUARTER = "2026Q3"

# ---------------------------------------------------------------- models
# Proposal v2 Section 9.2 and Stuart's 15 Oct guidance: Sonnet for extraction,
# comparison labels and brief writing; Opus kept for planning and hard calls.
# A cheaper model replaces Sonnet for extraction only if it matches Sonnet's
# accuracy on the development set.
MODEL_EXTRACT = "claude-sonnet-5-5"
MODEL_COMPARE = "claude-sonnet-5-5"
MODEL_BRIEF = "claude-sonnet-5-5"
MAX_TOKENS = 16000

# I/B/E/S consensus snapshots are monthly (statistics date around the third
# Thursday), so the last one before a mid-month release is normally 3-5 weeks
# old. Older than this and it is labelled stale, not presented as the
# release-day expectation (Stuart, 19 Oct; e.g. Q3 2026, where WRDS stops on
# 20 Aug 2026).
STALE_CONSENSUS_DAYS = 45
# Server-side refusal fallback (Claude API only). Set to False on Bedrock/Vertex.
USE_REFUSAL_FALLBACK = True

# Characters of document text sent per extraction call. The JPM pilot showed a
# 35k-character release producing about 13k output tokens (all quarterly
# columns are extracted), so batches stay well under MAX_TOKENS at 20k.
# MAX_TOKENS cannot go much higher without streaming (SDK timeout guard).
EXTRACT_BATCH_CHARS = 20000

# ---------------------------------------------------------------- materiality
# Proposal v2 Section 7.1. PROPOSED starting points, to calibrate on the
# development set and freeze before the held-out run. Not data values.
#   pct  = percent change of a dollar amount
#   bp   = change in basis points of a ratio that is reported in percent
THRESHOLDS = {
    "eps_vs_consensus_pct": 3.0,
    "eps_vs_consensus_abs": 0.05,
    "revenue_vs_consensus_pct": 2.0,
    "pretax_vs_consensus_pct": 5.0,
    "net_income_vs_consensus_pct": 5.0,
    "nii_qoq_pct": 2.0,
    "nii_yoy_pct": 5.0,
    "nim_qoq_bp": 5.0,
    "nim_yoy_bp": 10.0,
    "nonint_income_qoq_pct": 5.0,
    "ib_fees_yoy_pct": 15.0,
    "trading_yoy_pct": 10.0,
    "expense_qoq_pct": 3.0,
    "efficiency_qoq_bp": 100.0,
    "provision_qoq_pct": 15.0,
    "nco_ratio_qoq_bp": 10.0,
    "acl_ratio_qoq_bp": 5.0,
    "loans_deposits_qoq_pct": 2.0,
    "cet1_qoq_bp": 20.0,
    "segment_revenue_move_pct": 10.0,
    "segment_share_of_revenue_pct": 10.0,    # the move rule applies to segments at least this size
    "segment_growth_change_pp": 10.0,        # change in YoY growth, percentage points
    "default_qoq_pct": 5.0,
    "default_yoy_pct": 10.0,
}
