"""
The change record (task 5.2): the one format every detected change uses,
whether it comes from the system, a baseline (B1, B2) or a human labeler.
Because all three use it, they can be scored against each other by
evaluation/score.py. Proposal v2 Section 7.2 lists the fields.

CSV form: one row per change, columns in CSV_COLUMNS. Citations are packed
into one cell as "doc_id|location" pairs separated by " ; ".
"""
import csv
from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

# The 11 change categories (proposal v2 Section 7.2)
CATEGORIES = {
    1: "Results versus expectations",
    2: "Guidance change",
    3: "Segment inflection",
    4: "Margin and cost drivers",
    5: "KPI disclosure change",
    6: "Management language shift",
    7: "Topic emergence or disappearance",
    8: "New analyst questions",
    9: "Internal tension",
    10: "Capital allocation and balance sheet",
    11: "Accounting and reporting",
}

# Categories that need a transcript on both sides of the pair (proposal 6.5)
TRANSCRIPT_CATEGORIES = [6, 7, 8, 9]


class Basis(str, Enum):
    QOQ = "qoq"                # versus last quarter
    YOY = "yoy"                # versus the same quarter a year earlier
    GUIDANCE = "guidance"      # versus management's prior guidance
    CONSENSUS = "consensus"    # versus pre-release analyst consensus
    NONE = "none"              # no numeric comparison (new topic, new KPI, tension)


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    FLAT = "flat"
    BEAT = "beat"
    MISS = "miss"
    IN_LINE = "in_line"
    RAISED = "raised"
    LOWERED = "lowered"
    INITIATED = "initiated"
    WITHDRAWN = "withdrawn"
    NARROWED = "narrowed"
    WIDENED = "widened"
    REAFFIRMED = "reaffirmed"
    ADDED = "added"
    DROPPED = "dropped"
    REDEFINED = "redefined"
    EMERGED = "emerged"
    DISAPPEARED = "disappeared"
    SHIFT = "shift"            # language/tone change with no numeric direction
    NA = "na"


class Confidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Citation(BaseModel):
    doc_id: str = Field(description="doc_id from inventory/doc_manifest.csv, or the transcript doc_id")
    location: str = Field(default="", description="page, section, table or chunk_id inside the document")

    def to_cell(self) -> str:
        return self.doc_id + "|" + self.location

    @staticmethod
    def from_cell(cell: str) -> "Citation":
        parts = cell.split("|", 1)
        if len(parts) == 1:
            return Citation(doc_id=parts[0].strip())
        return Citation(doc_id=parts[0].strip(), location=parts[1].strip())


class ChangeRecord(BaseModel):
    change_id: str = Field(description="unique within a file, e.g. JPM_2024Q3_system_007")
    ticker: str
    quarter: str = Field(description="calendar quarter of the results, e.g. 2024Q3")
    source: str = Field(description="system, b1, b2, or human:<name>")
    category: int = Field(ge=1, le=11)
    metric_or_topic: str = Field(description="what changed, in words, e.g. 'Net interest income' or 'Office CRE'")
    kpi: str = Field(default="", description="canonical KPI key from the bank template, blank for narrative items")
    basis: Basis
    direction: Direction
    size: str = Field(default="", description="size as text in the source's own units, e.g. '+3%' or '+12 bp'")
    size_value: Optional[float] = Field(default=None, description="size as a number, in size_unit")
    size_unit: str = Field(default="", description="pct, bp, usd, usd_per_share, count")
    current_value: Optional[float] = None
    prior_value: Optional[float] = None
    value_unit: str = Field(default="", description="unit of current_value/prior_value: usd, pct, usd_per_share, ...")
    citations: list[Citation] = Field(default_factory=list)
    confidence: Confidence = Confidence.MEDIUM
    material: bool = True
    abstained: bool = False
    abstain_reason: str = ""
    comparability_flag: str = Field(default="", description="merger, recast, basis difference, ...")
    notes: str = ""
    # Labeling guide v2.1, Section 4.7: set by labelers on material rows; blank elsewhere
    priority: str = Field(default="", description="high, normal, or blank")
    driver: str = Field(default="", description="external, company, or blank")

    @field_validator("ticker")
    @classmethod
    def upper_ticker(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("priority")
    @classmethod
    def known_priority(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("", "high", "normal"):
            raise ValueError("priority must be high, normal or blank, not " + repr(v))
        return v

    @field_validator("driver")
    @classmethod
    def known_driver(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("", "external", "company"):
            raise ValueError("driver must be external, company or blank, not " + repr(v))
        return v

    @model_validator(mode="after")
    def citation_or_abstention(self):
        # Every claim carries a citation; only an abstention may have none.
        if not self.abstained and len(self.citations) == 0:
            raise ValueError(self.change_id + ": a change needs at least one citation unless it is an abstention")
        return self

    @property
    def bank_quarter(self) -> str:
        return self.ticker + "_" + self.quarter


CSV_COLUMNS = [
    "change_id", "ticker", "quarter", "source", "category", "metric_or_topic", "kpi",
    "basis", "direction", "size", "size_value", "size_unit", "current_value", "prior_value",
    "value_unit", "citations", "confidence", "material", "abstained", "abstain_reason",
    "comparability_flag", "notes", "priority", "driver",
]


def _number_to_cell(x: Optional[float]) -> str:
    if x is None:
        return ""
    return repr(float(x))


def _cell_to_number(s: str) -> Optional[float]:
    s = (s or "").strip()
    if s == "":
        return None
    return float(s)


def _cell_to_bool(s: str, default: bool) -> bool:
    s = (s or "").strip().lower()
    if s == "":
        return default
    return s in ("1", "true", "yes", "y")


def record_to_row(r: ChangeRecord) -> dict:
    cites = []
    for c in r.citations:
        cites.append(c.to_cell())
    return {
        "change_id": r.change_id,
        "ticker": r.ticker,
        "quarter": r.quarter,
        "source": r.source,
        "category": str(r.category),
        "metric_or_topic": r.metric_or_topic,
        "kpi": r.kpi,
        "basis": r.basis.value,
        "direction": r.direction.value,
        "size": r.size,
        "size_value": _number_to_cell(r.size_value),
        "size_unit": r.size_unit,
        "current_value": _number_to_cell(r.current_value),
        "prior_value": _number_to_cell(r.prior_value),
        "value_unit": r.value_unit,
        "citations": " ; ".join(cites),
        "confidence": r.confidence.value,
        "material": "true" if r.material else "false",
        "abstained": "true" if r.abstained else "false",
        "abstain_reason": r.abstain_reason,
        "comparability_flag": r.comparability_flag,
        "notes": r.notes,
        "priority": r.priority,
        "driver": r.driver,
    }


def row_to_record(row: dict) -> ChangeRecord:
    cites = []
    for cell in (row.get("citations") or "").split(";"):
        if cell.strip() != "":
            cites.append(Citation.from_cell(cell.strip()))
    return ChangeRecord(
        change_id=row["change_id"].strip(),
        ticker=row["ticker"],
        quarter=row["quarter"].strip(),
        source=row["source"].strip(),
        category=int(row["category"]),
        metric_or_topic=row.get("metric_or_topic", "").strip(),
        kpi=(row.get("kpi") or "").strip(),
        basis=Basis((row.get("basis") or "none").strip().lower()),
        direction=Direction((row.get("direction") or "na").strip().lower()),
        size=(row.get("size") or "").strip(),
        size_value=_cell_to_number(row.get("size_value")),
        size_unit=(row.get("size_unit") or "").strip(),
        current_value=_cell_to_number(row.get("current_value")),
        prior_value=_cell_to_number(row.get("prior_value")),
        value_unit=(row.get("value_unit") or "").strip(),
        citations=cites,
        confidence=Confidence((row.get("confidence") or "medium").strip().lower()),
        material=_cell_to_bool(row.get("material"), True),
        abstained=_cell_to_bool(row.get("abstained"), False),
        abstain_reason=(row.get("abstain_reason") or "").strip(),
        comparability_flag=(row.get("comparability_flag") or "").strip(),
        notes=(row.get("notes") or "").strip(),
        priority=(row.get("priority") or "").strip(),
        driver=(row.get("driver") or "").strip(),
    )


def write_changes(path: Path, records: list[ChangeRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for r in records:
            w.writerow(record_to_row(r))


def read_changes(path: Path) -> list[ChangeRecord]:
    """Read a change-record CSV. Rows that fail validation stop the read with
    the row number, so a labeler can fix the file."""
    records = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        line = 1
        for row in reader:
            line = line + 1
            if (row.get("change_id") or "").strip() == "":
                continue
            try:
                records.append(row_to_record(row))
            except Exception as e:
                raise ValueError(str(path) + " line " + str(line) + ": " + str(e)) from e
    return records
