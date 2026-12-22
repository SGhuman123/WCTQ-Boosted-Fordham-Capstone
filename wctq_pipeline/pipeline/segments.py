"""
Segment names. Banks print the same segment two ways ('Asset & Wealth
Management' in the supplement, 'AWM' in the release); labelers write either.
The comparison stage and the scorer use the same key so both agree on which
rows are the same segment.
"""
import re


def segment_key(name: str) -> str:
    """'Asset & Wealth Management' and 'AWM' get the same key (initials);
    a sub-segment ('CCB - Home Lending') keeps its own name."""
    if " - " in name:
        return name.lower()
    words = re.findall(r"[A-Za-z]+", name)
    if len(words) == 1 and words[0].isupper():
        return words[0]
    return "".join(w[0].upper() for w in words if w.lower() not in ("and", "of", "the"))


def same_segment(a: str, b: str) -> bool:
    """Same key ('AWM' = 'Asset & Wealth Management'), or one name's words
    start the other's ('Payment Services' and 'Payment Services, YoY growth')."""
    if segment_key(a) == segment_key(b):
        return True
    wa = [w for w in re.findall(r"[a-z]+", a.lower()) if w not in ("and", "of", "the")]
    wb = [w for w in re.findall(r"[a-z]+", b.lower()) if w not in ("and", "of", "the")]
    n = min(len(wa), len(wb))
    return n > 0 and wa[:n] == wb[:n]


def segment_of_topic(topic: str) -> str:
    """The segment named in a change's metric_or_topic: the part after the first
    ' - ' ('Net income - CIB'), or a final parenthesis with no digits
    ('Equity Markets revenue (CIB)'). '' when none is named. A qualifier in
    brackets after the segment ('Card Services (YoY)') is not part of it."""
    seg = ""
    if " - " in topic:
        seg = re.sub(r"\s*\([^)]*\)\s*$", "", topic.split(" - ", 1)[1]).strip()
    else:
        m = re.search(r"\(([^)0-9]+)\)\s*$", topic)
        if m:
            seg = m.group(1).strip()
    if seg.lower().replace("-", "").replace(" ", "") in ("firmwide", "total", "consolidated", "yoy", "qoq"):
        return ""
    return seg
