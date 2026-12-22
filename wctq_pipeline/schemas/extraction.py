"""
Stage 2 output schema: what the model fills when it reads chunks.
The model only copies what a document states. It never computes a number;
growth rates, surprises and changes are computed by code in stage 4.
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field

# Canonical KPI keys: proposal v2 Section 7.3 universal block plus sub-type extras.
# "other" is the open slot for bank-specific KPIs (category 5).
KPI_KEYS = [
    "total_net_revenue", "nii", "nii_ex_markets", "noninterest_income", "noninterest_expense",
    "ppnr", "provision", "pretax_income", "net_income", "eps_diluted", "eps_adjusted", "rotce", "roe", "tbvps",
    "nim", "efficiency_ratio", "avg_loans", "avg_deposits", "period_end_loans",
    "period_end_deposits", "acl", "acl_ratio", "nco", "nco_ratio", "npl", "cet1_ratio", "slr",
    "buybacks", "dividend_per_share", "ib_fees", "markets_revenue", "fixed_income_markets",
    "equity_markets", "card_nco_rate", "card_delinquency_30plus", "auc_a", "aum",
    "client_assets", "net_new_assets", "deposit_cost", "segment_revenue", "segment_net_income",
    "notable_item", "other",
]

KpiKey = Literal[
    "total_net_revenue", "nii", "nii_ex_markets", "noninterest_income", "noninterest_expense",
    "ppnr", "provision", "pretax_income", "net_income", "eps_diluted", "eps_adjusted", "rotce", "roe", "tbvps",
    "nim", "efficiency_ratio", "avg_loans", "avg_deposits", "period_end_loans",
    "period_end_deposits", "acl", "acl_ratio", "nco", "nco_ratio", "npl", "cet1_ratio", "slr",
    "buybacks", "dividend_per_share", "ib_fees", "markets_revenue", "fixed_income_markets",
    "equity_markets", "card_nco_rate", "card_delinquency_30plus", "auc_a", "aum",
    "client_assets", "net_new_assets", "deposit_cost", "segment_revenue", "segment_net_income",
    "notable_item", "other",
]

Unit = Literal["usd", "usd_per_share", "pct", "bp", "count", "ratio"]
Scale = Literal["units", "thousands", "millions", "billions", "trillions"]


class ExtractedMetric(BaseModel):
    kpi: KpiKey
    label_as_written: str = Field(description="the row or phrase label exactly as the document writes it")
    segment: str = Field(default="", description="business segment if the figure is segment-level, else blank for firmwide")
    value_text: str = Field(description="the number exactly as printed, without the unit word, e.g. '12.9' or '(1,234)'")
    value: float = Field(description="value_text as a number in the stated scale; parentheses mean negative")
    unit: Unit
    scale: Scale = Field(description="scale stated by the document for this number (table header or prose)")
    period_end: str = Field(description="end date of the period this number is for, YYYY-MM-DD")
    period_type: Literal["quarter", "ytd", "year", "instant"]
    basis_note: str = Field(default="", description="GAAP, managed, FTE, adjusted, ex-markets, as reported, ...")
    quote: str = Field(description="verbatim span from the chunk that contains the number")
    chunk_id: str


class GuidanceItem(BaseModel):
    kpi: KpiKey
    label_as_written: str
    period_covered: str = Field(description="period the guidance is for, e.g. 'FY2024' or '4Q24'")
    statement: str = Field(description="one-line paraphrase of what management guided")
    low_text: str = Field(default="", description="low end exactly as printed, blank if none")
    high_text: str = Field(default="", description="high end exactly as printed, blank if none")
    point_text: str = Field(default="", description="point estimate exactly as printed, blank if a range or none")
    unit: Unit
    scale: Scale
    qualifier: str = Field(default="", description="e.g. 'about', 'approximately', 'slightly above', 'low single digits'")
    management_says_changed: str = Field(default="", description="if the document itself says the guidance was raised, lowered or reaffirmed, the words it uses; else blank")
    quote: str
    chunk_id: str


class Statement(BaseModel):
    topic: str = Field(description="short topic label, e.g. 'consumer credit', 'deposit competition', 'NII outlook'")
    stance: str = Field(description="management's stance in a few words, e.g. 'normalizing, no deterioration'")
    speaker: str = ""
    part: Literal["prepared_remarks", "qa", "release", "other"]
    quote: str
    chunk_id: str


class AnalystQuestion(BaseModel):
    topic: str
    analyst: str = ""
    firm: str = ""
    quote: str
    chunk_id: str


class ExtractionResult(BaseModel):
    metrics: list[ExtractedMetric] = Field(default_factory=list)
    guidance: list[GuidanceItem] = Field(default_factory=list)
    statements: list[Statement] = Field(default_factory=list)
    questions: list[AnalystQuestion] = Field(default_factory=list)


class NarrativeChange(BaseModel):
    category: Literal[6, 7, 8, 9]
    topic: str
    direction: Literal["shift", "emerged", "disappeared", "na"]
    explanation: str = Field(description="one sentence, no numbers that are not in the quotes")
    current_quote: str = ""
    current_chunk_id: str = ""
    prior_quote: str = ""
    prior_chunk_id: str = ""
    confidence: Literal["high", "medium", "low"]


class NarrativeComparison(BaseModel):
    changes: list[NarrativeChange] = Field(default_factory=list)
