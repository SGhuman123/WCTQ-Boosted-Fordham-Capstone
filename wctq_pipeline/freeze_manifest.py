"""
Record what the frozen system is, so the held-out run can be shown to use
exactly it (task split 14 Nov, freeze Sat 21 Nov).

    python -m wctq_pipeline.freeze_manifest --out docs/freeze_manifest.json
    python -m wctq_pipeline.freeze_manifest --check docs/freeze_manifest.json

The manifest holds the git commit, the models, the thresholds and the SHA-256
of every code, prompt, config and input-data file the run reads. Hashes only:
no data values. --check recomputes them and lists anything that changed.
"""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from wctq_pipeline import settings

PIPELINE_DIR = Path(__file__).resolve().parent
REPO = PIPELINE_DIR.parent


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def frozen_files() -> dict:
    """{label: path} for everything the held-out run reads, except the raw
    filings (their hashes are already in the document manifest)."""
    files = {}
    for p in sorted(PIPELINE_DIR.rglob("*.py")):
        if "tests" in p.parts or "__pycache__" in p.parts:
            continue
        files["code/" + str(p.relative_to(PIPELINE_DIR))] = p
    for folder in ("prompts", "config", "retrieval"):
        for p in sorted((PIPELINE_DIR / folder).glob("*")):
            if p.is_file() and p.suffix in (".md", ".csv", ".json"):
                files[folder + "/" + p.name] = p
    data = {
        "data/doc_manifest.csv": settings.MANIFEST,
        "data/exhibit_map.csv": settings.EXHIBIT_MAP,
        "data/id_crosswalk.csv": settings.CROSSWALK,
        "data/xbrl_facts_first_reported.parquet": settings.XBRL_FIRST,
        "data/ibes_consensus.parquet": settings.IBES_EPS,
        "data/ibes_consensus_other_adj.parquet": settings.IBES_OTHER,
        "data/boosted_decks_manifest.csv": settings.BOOSTED_DECKS_MANIFEST,
    }
    # Both Bloomberg workbooks are named, so a missing one is reported as
    # missing rather than silently left out (Aryan, 21 Nov). Hashed only,
    # never opened for reading values.
    dev = settings.RESTRICTED / "bloomberg" / settings.BLOOMBERG_DEV_FILE
    test = settings.bloomberg_test_path()
    data["data/bloomberg/" + dev.name] = dev
    data["data/bloomberg/" + test.name] = test
    files.update(data)
    rubric = REPO / "labels" / "labeling_guide_v2.2_DRAFT.md"
    final = REPO / "labels" / "labeling_guide_v2.2.md"
    files["rubric"] = final if final.exists() else rubric
    return files


def decks_text_hash() -> str | None:
    """One SHA-256 over every converted Boosted deck (script 18's .txt files):
    each file's relative path and hash, in sorted order. The pipeline reads
    these as the deck where no same-day EDGAR deck exists, so a different
    conversion (e.g. another pdftotext version) shows up as a change.
    Hashes only; the text is never read for its content."""
    root = settings.BOOSTED_DECKS_TEXT
    if not root.is_dir():
        return None
    h = hashlib.sha256()
    n = 0
    for p in sorted(root.rglob("*.txt")):
        h.update((str(p.relative_to(root)) + "\t" + sha256(p) + "\n").encode())
        n = n + 1
    return h.hexdigest() + " (" + str(n) + " files)" if n else None


def build() -> dict:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "wctq_pipeline", "labels"], cwd=REPO,
                           capture_output=True, text=True).stdout.strip()
    hashes = {}
    missing = []
    for label, path in frozen_files().items():
        if Path(path).exists():
            hashes[label] = sha256(Path(path))
        else:
            missing.append(label)
    decks = decks_text_hash()
    if decks:
        hashes["data/boosted_decks_text/"] = decks
    else:
        missing.append("data/boosted_decks_text/")
    return {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": commit,
        "uncommitted_changes_in_pipeline_or_labels": bool(dirty),
        "models": {"extract": settings.MODEL_EXTRACT, "compare": settings.MODEL_COMPARE,
                   "brief": settings.MODEL_BRIEF},
        "thresholds": settings.THRESHOLDS,
        "stale_consensus_days": settings.STALE_CONSENSUS_DAYS,
        "transcript_sources": settings.TRANSCRIPT_SOURCES,
        "test_banks": settings.TEST,
        "held_out_quarter": settings.HELD_OUT_QUARTER,
        "sha256": hashes,
        "missing": missing,
    }


def check(saved: dict) -> list[str]:
    now = build()
    changes = []
    for key in ("models", "thresholds", "stale_consensus_days", "transcript_sources", "test_banks",
                "held_out_quarter"):
        if saved.get(key) != now.get(key):
            changes.append(key)
    for label in sorted(set(saved["sha256"]) | set(now["sha256"])):
        if saved["sha256"].get(label) != now["sha256"].get(label):
            changes.append(label)
    return changes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="write the manifest here")
    ap.add_argument("--check", help="compare the current state with this saved manifest")
    args = ap.parse_args()
    if args.check:
        changes = check(json.loads(Path(args.check).read_text()))
        print("unchanged since the freeze" if not changes else "CHANGED: " + ", ".join(changes))
        raise SystemExit(1 if changes else 0)
    m = build()
    if args.out:
        Path(args.out).write_text(json.dumps(m, indent=1) + "\n")
        print("wrote", args.out, "-", len(m["sha256"]), "files hashed; commit", m["git_commit"][:7],
              "; missing:", m["missing"] or "none", "; uncommitted changes:", m["uncommitted_changes_in_pipeline_or_labels"])
    else:
        print(json.dumps(m, indent=1))


if __name__ == "__main__":
    main()
