"""
Stages 5 and 6: rank the candidate changes and write the cited brief.

Every number in the brief is formatted by code from a field of the change
record; sentences are templates, not model prose. check_numbers() is the
final gate (proposal 6.2): it rejects any sentence containing a number that
is not one of the record's own formatted values.
"""
import re

from wctq_pipeline.schemas.change_record import CATEGORIES, Basis, ChangeRecord, Direction

BRIEF_TOP_N = 12
PRIORITY = {1: 10.0, 2: 9.0, 10: 3.0, 11: 3.0, 9: 2.5, 6: 2.0, 7: 2.0, 8: 2.0, 5: 1.0, 3: 0.0, 4: 0.0}
# Guidance in the brief (16 Nov). Banks repeat one guidance item across the
# release, deck and call in different words, which can fill the brief. One
# brief slot per guided KPI, at most MAX_GUIDANCE_IN_BRIEF guidance items in
# all; the rest stay in the appendix and in the change list, so recall is
# unaffected. A changed guided figure ranks above a new item, and a new item
# above a wording change.
MAX_GUIDANCE_IN_BRIEF = 4
# Guidance on these KPIs is high priority under rubric 4.7 ("any change to
# full-year guidance on NII, expense or credit"), so it ranks first.
CORE_GUIDANCE_KPIS = ["nii", "nii_ex_markets", "noninterest_expense", "provision", "nco_ratio", "acl_ratio"]
GUIDANCE_ORDER = {Direction.RAISED: 0.3, Direction.LOWERED: 0.3, Direction.NARROWED: 0.2, Direction.WIDENED: 0.2,
                  Direction.WITHDRAWN: 0.2, Direction.INITIATED: 0.1}


def fmt_value(x, unit: str) -> str:
    if x is None:
        return "n/a"
    if unit == "usd":
        if abs(x) >= 1e9:
            return "$" + format(x / 1e9, ",.1f") + "bn"
        if abs(x) >= 1e6:
            return "$" + format(x / 1e6, ",.0f") + "mm"
        return "$" + format(x, ",.0f")
    if unit == "usd_per_share":
        return "$" + format(x, ",.2f")
    if unit == "pct":
        return format(x, ".2f") + "%"
    return format(x, ",.2f") + (" " + unit if unit else "")


def _score(r: ChangeRecord) -> float:
    m = re.search(r"score=([0-9.]+)", r.notes)
    numeric = float(m.group(1)) if m else 0.0
    if r.basis == Basis.GUIDANCE:
        numeric = numeric + GUIDANCE_ORDER.get(r.direction, 0.0)
        if r.kpi in CORE_GUIDANCE_KPIS:
            numeric = numeric + 0.5
    return PRIORITY.get(r.category, 0.0) + numeric


def _guidance_key(r: ChangeRecord):
    """Guidance rows about the same KPI share one brief slot. Rows without a
    KPI key ('other' or blank) are not grouped: their topics differ."""
    if r.basis != Basis.GUIDANCE or r.kpi in ("", "other"):
        return None
    return r.kpi


def rank(records: list[ChangeRecord]) -> tuple[list, list, list]:
    """Returns (brief items, appendix items, abstentions)."""
    material = []
    other = []
    abstained = []
    for r in records:
        if r.abstained:
            abstained.append(r)
        elif r.material:
            material.append(r)
        else:
            other.append(r)
    material.sort(key=lambda r: (-_score(r), r.change_id))
    other.sort(key=lambda r: (-_score(r), r.change_id))
    top = []
    held = []
    seen_kpis = []
    n_guidance = 0
    for r in material:
        if len(top) == BRIEF_TOP_N:
            held.append(r)
            continue
        if r.basis == Basis.GUIDANCE:
            key = _guidance_key(r)
            if n_guidance == MAX_GUIDANCE_IN_BRIEF or (key is not None and key in seen_kpis):
                held.append(r)
                continue
            n_guidance = n_guidance + 1
            if key is not None:
                seen_kpis.append(key)
        top.append(r)
    appendix = held + other
    return top, appendix, abstained


def sentence(r: ChangeRecord) -> str:
    unit = r.value_unit.split(" ")[0]
    if r.basis in (Basis.QOQ, Basis.YOY):
        word = {"up": "up", "down": "down", "flat": "unchanged"}.get(r.direction.value, r.direction.value)
        return (r.metric_or_topic + " " + word + " " + r.size.lstrip("+-") + " " + r.basis.value.upper() + ", to "
                + fmt_value(r.current_value, unit) + " from " + fmt_value(r.prior_value, unit) + ".")
    if r.basis == Basis.CONSENSUS:
        word = {"beat": "beat", "miss": "missed", "in_line": "in line with"}[r.direction.value]
        return (r.metric_or_topic.replace(" vs consensus", "") + " " + word + " consensus (" + r.size + "): "
                + fmt_value(r.current_value, unit) + " vs " + fmt_value(r.prior_value, unit) + ".")
    if r.basis == Basis.GUIDANCE:
        if r.direction in (Direction.RAISED, Direction.LOWERED, Direction.NARROWED, Direction.WIDENED,
                           Direction.REAFFIRMED) and r.current_value is not None:
            return (r.metric_or_topic + ": guidance " + r.direction.value + ", midpoint "
                    + format(r.current_value, ",.2f") + " vs " + format(r.prior_value, ",.2f")
                    + " (" + r.value_unit + ").")
        if r.direction == Direction.INITIATED:
            return r.metric_or_topic + ": new guidance item, not given last quarter."
        return r.metric_or_topic + ": guidance wording changed; see sources (human review)."
    # Narrative and disclosure items: the explanation was checked against the quotes in stage 4.
    text = r.notes.split(" [human review]")[0]
    if r.category == 5:
        return r.metric_or_topic + ": KPI " + r.direction.value + " (candidate)."
    return r.metric_or_topic + ": " + text


def allowed_numbers(r: ChangeRecord) -> list[str]:
    unit = r.value_unit.split(" ")[0]
    out = [r.size, fmt_value(r.current_value, unit), fmt_value(r.prior_value, unit)]
    if r.current_value is not None:
        out.append(format(r.current_value, ",.2f"))
    if r.prior_value is not None:
        out.append(format(r.prior_value, ",.2f"))
    return out


NUMBER = re.compile(r"\d[\d,]*\.?\d*")


def check_numbers(text: str, r: ChangeRecord, extra_text: str = "") -> bool:
    """True if every number in text appears in the record's formatted values
    (or in extra_text, e.g. the metric name '2Q24' or a checked quote)."""
    allowed = " ".join(allowed_numbers(r)) + " " + r.metric_or_topic + " " + extra_text
    for n in NUMBER.findall(text):
        if n.rstrip(".,") not in allowed:
            return False
    return True


def cite(r: ChangeRecord) -> str:
    parts = []
    for c in r.citations:
        parts.append(c.doc_id + (" @ " + c.location if c.location and c.location != c.doc_id else ""))
    return "; ".join(parts)


def write_brief(path, ticker: str, quarter: str, records: list[ChangeRecord], header_lines: list[str]) -> dict:
    top, appendix, abstained = rank(records)
    lines = ["# " + ticker + " " + quarter + ": what changed", ""]
    lines.extend(header_lines)
    lines.append("")
    lines.append("## Material changes (ranked)")
    lines.append("")
    rejected = 0
    n = 0
    for r in top:
        s = sentence(r)
        if not check_numbers(s, r, r.notes if r.basis == Basis.NONE else ""):
            rejected = rejected + 1
            s = r.metric_or_topic + ": [sentence withheld: number not in the verified record]"
        n = n + 1
        flag = (" *(" + r.comparability_flag + ")*") if r.comparability_flag else ""
        conf = " *[" + r.confidence.value + " confidence]*" if r.confidence.value != "high" else ""
        lines.append(str(n) + ". **[" + str(r.category) + " " + CATEGORIES[r.category] + "]** " + s + flag + conf)
        lines.append("   Source: " + cite(r))
    lines.append("")
    lines.append("## Not assessed")
    lines.append("")
    if len(abstained) == 0:
        lines.append("Nothing: every category had the documents it needs.")
    for r in abstained:
        lines.append("- Category " + str(r.category) + " (" + CATEGORIES[r.category] + "): " + r.abstain_reason)
    lines.append("")
    lines.append("## Appendix: other computed changes")
    lines.append("")
    for r in appendix:
        lines.append("- [" + str(r.category) + "] " + sentence(r) + " (" + cite(r) + ")")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return {"brief_items": len(top), "appendix_items": len(appendix), "abstentions": len(abstained),
            "sentences_withheld": rejected}
