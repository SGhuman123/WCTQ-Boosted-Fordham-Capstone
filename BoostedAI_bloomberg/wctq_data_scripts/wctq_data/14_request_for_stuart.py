"""
Step 14 (banks): the missing-documents list for Stuart (handoff Section 5.7).

Reads inventory/gaps.csv (from 10_coverage.py) and keeps the transcript and
deck gaps, prioritised:
  0  Q3 2026 transcripts (held-out test; not in gaps.csv), test banks first
  1  development window 2023Q4-2024Q4, and 2026Q2 for test banks (prior quarter)
  2  recent history 2025Q1-2026Q2
Supplement gaps are listed separately: those usually come from bank
investor-relations sites, which we check ourselves first.

Only descriptions go to Stuart, never licensed files.

Run:   python 14_request_for_stuart.py   (after 10_coverage.py)
Output: inventory/request_for_stuart.csv, inventory/supplement_gaps.csv
"""
import csv
from config import INVENTORY, WATCHLIST, TEST

DEV_WINDOW = ["2023Q4", "2024Q1", "2024Q2", "2024Q3", "2024Q4"]
RECENT = ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2"]


def sort_key(row):
    return (row["priority"], row["ticker"], row["quarter"])


def main():
    gaps = []
    with open(INVENTORY / "gaps.csv") as f:
        for row in csv.DictReader(f):
            gaps.append(row)

    request = []
    # Q3 2026 transcripts for every bank: test banks first
    for t in TEST:
        request.append({"ticker": t, "quarter": "2026Q3", "missing": "transcript",
                        "priority": "0 held-out test (test bank)"})
    for t in WATCHLIST:
        if t not in TEST:
            request.append({"ticker": t, "quarter": "2026Q3", "missing": "transcript",
                            "priority": "0 held-out (development bank)"})

    supplement_gaps = []
    for r in gaps:
        if r["missing"] == "supplement":
            supplement_gaps.append(r)
            continue
        if r["missing"] not in ("transcript", "deck"):
            continue
        priority = ""
        if r["quarter"] in DEV_WINDOW:
            priority = "1 development"
        elif r["quarter"] == "2026Q2" and r["ticker"] in TEST:
            priority = "1 prior quarter for test"
        elif r["quarter"] in RECENT:
            priority = "2 recent history"
        if priority:
            request.append({"ticker": r["ticker"], "quarter": r["quarter"],
                            "missing": r["missing"], "priority": priority})

    request.sort(key=sort_key)
    with open(INVENTORY / "request_for_stuart.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["ticker", "quarter", "missing", "priority"])
        writer.writeheader()
        for row in request:
            writer.writerow(row)
    with open(INVENTORY / "supplement_gaps.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["ticker", "quarter", "missing"])
        writer.writeheader()
        for row in supplement_gaps:
            writer.writerow(row)

    counts = {}
    for row in request:
        key = (row["priority"], row["missing"])
        counts[key] = counts.get(key, 0) + 1
    print("Request for Stuart (priority, document): count")
    for key in sorted(counts):
        print(f"  {key[0]:32s} {key[1]:11s} {counts[key]}")
    print(f"\n{len(request)} rows -> {INVENTORY / 'request_for_stuart.csv'}")
    print(f"{len(supplement_gaps)} supplement gaps (check IR sites) -> {INVENTORY / 'supplement_gaps.csv'}")


if __name__ == "__main__":
    main()
