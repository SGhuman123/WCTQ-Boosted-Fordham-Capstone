"""
Step 1: find out what Fordham's WRDS subscription actually includes.

Why first: the answer decides the whole transcript and guidance plan.
Runs in about 2 minutes and downloads almost nothing.

Run:   python 01_wrds_inventory.py
Output: inventory/wrds_access.csv  and a printed summary.
Send the printed summary to Claude (or An) before running 05_wrds_pull.py.
"""
import csv
import wrds
from config import WRDS_USERNAME, INVENTORY

# Libraries that matter to one or both projects, and why.
WANTED = {
    "comp": "Compustat quarterly fundamentals (fundq), company header",
    "comp_segments_hist": "Compustat historical segments",
    "comp_segments_hist_daily": "Compustat segments (daily-updated version)",
    "compsnap": "Compustat Snapshot = point-in-time / as-first-reported",
    "comp_snapshot": "Compustat Snapshot (alternate library name)",
    "crsp": "CRSP prices and returns; CCM link table",
    "crsp_a_ccm": "CRSP-Compustat merged link table",
    "ibes": "I/B/E/S consensus, actuals, announcement dates",
    "tr_ibes": "I/B/E/S (alternate library name)",
    "ibes_guidance": "I/B/E/S Guidance (management guidance history)",
    "tr_ibes_guidance": "I/B/E/S Guidance (alternate library name)",
    "ciq": "Capital IQ (company IDs, key developments)",
    "ciq_transcripts": "Capital IQ Transcripts = the main data gap",
    "ciq_common": "Capital IQ common tables incl. gvkey links",
    "ciq_keydev": "Capital IQ Key Developments (events, guidance flags)",
    "optionm": "OptionMetrics (implied move around earnings) - optional",
    "optionm_all": "OptionMetrics (alternate library name) - optional",
    "ravenpack": "RavenPack news analytics - optional",
    "rpna": "RavenPack (alternate library name) - optional",
    "wrdsapps": "WRDS linking tables (IBES-CRSP link)",
    "wrdsapps_link_crsp_ibes": "IBES-CRSP link (newer library name)",
    "ff": "Fama-French factors",
}

# Keywords to search for in table names across every library you can see.
KEYWORDS = ["transcript", "guid", "snap", "seg", "keydev"]


def try_query(db, library, table):
    """Return 'yes' if one row can be read, otherwise the error text."""
    try:
        db.raw_sql(f"select * from {library}.{table} limit 1")
        return "yes"
    except Exception as error:   # permission denied, missing table, etc.
        return "no: " + str(error).splitlines()[0][:120]


def main():
    db = wrds.Connection(wrds_username=WRDS_USERNAME)
    visible = db.list_libraries()
    print(f"You can see {len(visible)} libraries.\n")

    rows = []
    print("=== Libraries the projects need ===")
    for library, purpose in WANTED.items():
        if library not in visible:
            status = "not visible"
            first_table = ""
        else:
            tables = db.list_tables(library=library)
            first_table = tables[0] if tables else ""
            status = try_query(db, library, first_table) if first_table else "empty"
        print(f"{library:28s} {status:14.14s} {purpose}")
        rows.append([library, purpose, status, first_table])

    print("\n=== Tables whose names match key words ===")
    hits = []
    for library in visible:
        try:
            tables = db.list_tables(library=library)
        except Exception:
            continue
        for table in tables:
            for word in KEYWORDS:
                if word in table.lower():
                    hits.append([library, table, word])
                    break
    for library, table, word in hits:
        print(f"{word:11s} {library}.{table}")

    with open(INVENTORY / "wrds_access.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["library", "purpose", "readable", "example_table"])
        writer.writerows(rows)
    with open(INVENTORY / "wrds_keyword_tables.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["library", "table", "matched_word"])
        writer.writerows(hits)
    print(f"\nSaved to {INVENTORY}")
    db.close()


if __name__ == "__main__":
    main()
