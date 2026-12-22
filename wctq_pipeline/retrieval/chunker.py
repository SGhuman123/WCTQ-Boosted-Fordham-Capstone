"""
Chunker for the retrieval layer (Aryan, task 6.1). Cuts one document into
chunks in the shared chunk format (docs/shared_formats.md, section 2;
schemas/chunk.py), following proposal v2 Sections 6.2 and 9:

- Chunks follow the document's own sections. A chunk never spans two
  sections or two pages, so `section` and `page` are exact location IDs.
- Paragraphs are kept whole. Consecutive paragraphs of one section and page
  are grouped up to TEXT_TARGET_CHARS. Only a single paragraph longer than
  TEXT_MAX_CHARS (a deck slide flattened to one block, a long answer on the
  call) is split, and then only at sentence ends.
- A table row is never split. A table that fits in TABLE_MAX_CHARS is one
  chunk; a longer one is split between rows and its header rows (the rows
  above the first row with numbers) are repeated at the top of each part.
- `section` is the nearest heading; for a table it is the table's own title
  (e.g. "CONSOLIDATED BALANCE SHEETS"), skipping running headers that repeat
  on every page (company name, "THIRD QUARTER 2024"). For transcripts it is
  "prepared_remarks - <speaker>" or "qa - <speaker>".

The HTML walk (page breaks, table cells) reuses the helpers of the interim
chunker in pipeline/docs.py, so both read EDGAR files the same way.
"""
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

from wctq_pipeline.pipeline.docs import (BLOCK_TAGS, SPEAKER_LINE, _has_page_break, _is_heading,
                                         _table_rows, chunks_for_document)
from wctq_pipeline.schemas.chunk import Chunk

CHUNKER_VERSION = "retrieval-v1"   # bump when chunking changes; invalidates the index
TEXT_TARGET_CHARS = 1500
TEXT_MAX_CHARS = 2500
TABLE_MAX_CHARS = 3000
MAX_HEADER_ROWS = 6
SECTION_MAX_CHARS = 150

_NUMBER_CELL = re.compile(r"^[(\-–$]*\s*[\d][\d,]*(\.\d+)?\s*[)%x]*\s*(bps?|pts?)?\)?$", re.IGNORECASE)
_SENTENCE_END = re.compile(r"(?<=[.?!])\s+")


# ---------------------------------------------------------------- small helpers
def make_chunk_id(doc_id: str, n: int) -> str:
    return doc_id + "#" + str(n).zfill(4)


def is_number_cell(cell: str) -> bool:
    return bool(_NUMBER_CELL.match(cell.strip()))


def header_row_count(rows: list[str]) -> int:
    """Rows above the first row that has a number in any cell after the label.
    Those are the column headers repeated when a table is split."""
    for i, row in enumerate(rows):
        cells = row.split(" | ")
        for cell in cells[1:]:
            if is_number_cell(cell):
                return min(i, MAX_HEADER_ROWS)
        if len(cells) == 1 and i > 0 and is_number_cell(cells[0]):
            return min(i, MAX_HEADER_ROWS)
    return min(1, len(rows))


def split_table(rows: list[str], max_chars: int = TABLE_MAX_CHARS) -> list[list[str]]:
    """Split a table between rows. Every part starts with the header rows.
    A single row longer than max_chars still stays whole in its own part."""
    total = sum(len(r) + 1 for r in rows)
    if total <= max_chars:
        return [list(rows)]
    n_head = header_row_count(rows)
    header = rows[:n_head]
    head_size = sum(len(r) + 1 for r in header)
    parts = []
    part = list(header)
    size = head_size
    for r in rows[n_head:]:
        if size + len(r) + 1 > max_chars and len(part) > len(header):
            parts.append(part)
            part = list(header)
            size = head_size
        part.append(r)
        size = size + len(r) + 1
    if len(part) > len(header) or len(parts) == 0:
        parts.append(part)
    return parts


def split_long_text(text: str, max_chars: int = TEXT_MAX_CHARS) -> list[str]:
    """Split one over-long paragraph at sentence ends (never mid-sentence)."""
    if len(text) <= max_chars:
        return [text]
    pieces = []
    current = ""
    for sentence in _SENTENCE_END.split(text):
        if current != "" and len(current) + len(sentence) + 1 > max_chars:
            pieces.append(current)
            current = ""
        current = (current + " " + sentence).strip()
    if current != "":
        pieces.append(current)
    # A "sentence" longer than max_chars (no punctuation at all) is split at spaces.
    out = []
    for p in pieces:
        while len(p) > max_chars:
            cut = p.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            out.append(p[:cut].strip())
            p = p[cut:].strip()
        if p != "":
            out.append(p)
    return out


def _hidden(el: Tag) -> bool:
    """Inline-XBRL 10-Qs carry a hidden ix:header block (contexts, units, about
    200k characters of tags). It is not part of the readable document."""
    if el.name == "ix:header":
        return True
    style = (el.get("style") or "").replace(" ", "").lower()
    return "display:none" in style


_FOOTNOTE_WORD = re.compile(r"^([A-Za-z&().,'/\-]+)\d+$")


def deck_slide_title(text: str, max_words: int = 8) -> str:
    """Decks flatten each slide to one text block with no heading tags. Take the
    slide's leading words as its title, stopping at the first number or
    footnote marker ('Outlook1 1 See notes' -> 'Outlook')."""
    words = text.split()
    title = []
    for i, w in enumerate(words[:max_words]):
        m = _FOOTNOTE_WORD.match(w)
        if m:
            title.append(m.group(1))
            break
        if i > 0 and re.search(r"[\d$%]", w):
            break
        if i == 0 and re.fullmatch(r"[\d$%.,()\-]+", w):
            break
        title.append(w)
    return " ".join(title).strip()


# ---------------------------------------------------------------- HTML: events
def _html_events(path: Path) -> list[tuple]:
    """Walk the HTML once and return ("para", text, page) and
    ("table", rows, page) events in reading order."""
    with open(path, "rb") as f:
        soup = BeautifulSoup(f.read(), "lxml")
    events = []
    state = {"page": 1}

    def walk(el):
        if isinstance(el, NavigableString) or not isinstance(el, Tag):
            return
        if el.name in ("script", "style", "head", "title") or _hidden(el):
            return
        if el.name == "hr" or _has_page_break(el, "before"):
            state["page"] = state["page"] + 1
        if el.name == "table":
            rows = _table_rows(el)
            if len(rows) > 0:
                events.append(("table", rows, state["page"]))
        elif el.name in BLOCK_TAGS and el.find(BLOCK_TAGS + ["table"]) is None:
            text = re.sub(r"\s+", " ", el.get_text(" ", strip=True).replace("\xa0", " ")).strip()
            if text != "":
                events.append(("para", text, state["page"]))
        else:
            for child in el.children:
                walk(child)
        if _has_page_break(el, "after"):
            state["page"] = state["page"] + 1

    root = soup.body if soup.body is not None else soup
    for child in root.children:
        walk(child)
    return events


def _running_lines(events: list[tuple]) -> set:
    """Short lines that repeat on many pages (running headers and footers such
    as the company name or 'THIRD QUARTER 2024'). They are never section names."""
    counts = Counter()
    for kind, payload, _ in events:
        if kind == "para" and len(payload) <= 80:
            counts[payload] = counts[payload] + 1
        elif kind == "table":
            for row in payload[:3]:
                if " | " not in row and len(row) <= 80:
                    counts[row] = counts[row] + 1
    return {line for line, n in counts.items() if n >= 3}


def _table_title(rows: list[str], running: set) -> str:
    for row in rows[:4]:
        if " | " in row or row in running:
            continue
        if row.startswith("(") or is_number_cell(row):
            continue
        letters = re.sub(r"[^A-Za-z]", "", row)
        if len(letters) >= 4 and len(row) <= 120 and (_is_heading(row) or len(row.split()) >= 2):
            return row
    return ""


# ---------------------------------------------------------------- HTML: chunks
def chunk_html(path: Path, doc_id: str, ticker: str, quarter: str, doc_type: str) -> list[Chunk]:
    events = _html_events(path)
    running = _running_lines(events)
    chunks = []
    section = ""
    buffer = []
    buffer_page = None
    last_page = None

    def add(text, is_table, page, sec):
        chunks.append(Chunk(chunk_id=make_chunk_id(doc_id, len(chunks)), doc_id=doc_id, ticker=ticker,
                            quarter=quarter, doc_type=doc_type, section=sec[:SECTION_MAX_CHARS],
                            page=str(page), is_table=is_table, text=text))

    def flush():
        nonlocal buffer
        if len(buffer) > 0:
            add("\n".join(buffer), False, buffer_page, section)
        buffer = []

    for kind, payload, page in events:
        if kind == "para":
            text = payload
            if text in running:
                continue                      # running header/footer: not content
            if _is_heading(text):
                flush()
                section = text
            elif doc_type == "deck" and page != last_page:
                flush()
                section = deck_slide_title(text) or ("slide on page " + str(page))
            last_page = page
            if buffer_page is not None and page != buffer_page:
                flush()
            size = sum(len(b) + 1 for b in buffer)
            if len(buffer) > 0 and size + len(text) > TEXT_TARGET_CHARS:
                flush()
            if len(buffer) == 0:
                buffer_page = page
            if len(text) > TEXT_MAX_CHARS:
                flush()
                for piece in split_long_text(text):
                    add(piece, False, page, section)
                continue
            buffer.append(text)
        else:
            flush()
            rows = payload                    # every row kept, nothing dropped from tables
            title = _table_title(rows, running)
            if title != "":
                section = title               # footnotes after a table belong to it
            for part in split_table(rows):
                add("\n".join(part), True, page, section)
    flush()
    return chunks


# ---------------------------------------------------------------- transcripts
def chunk_transcript(path: Path, doc_id: str, ticker: str, quarter: str) -> list[Chunk]:
    """One chunk per speaker turn; turns longer than TEXT_MAX_CHARS are split at
    sentence ends. Same speaker parsing and Q&A rule as pipeline/docs.py."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    turns = []
    for line in lines:
        line = line.strip()
        if line == "":
            continue
        m = SPEAKER_LINE.match(line)
        if m:
            turns.append([m.group(1).strip(), m.group(2).strip()])
        elif len(turns) > 0:
            turns[-1][1] = turns[-1][1] + " " + line
        else:
            turns.append(["Unknown", line])
    chunks = []
    part = "prepared_remarks"
    for i, (speaker, text) in enumerate(turns):
        if part == "prepared_remarks" and speaker.lower() == "operator" and i > 0 and "question" in text.lower():
            part = "qa"
        for piece in split_long_text(text):
            chunks.append(Chunk(chunk_id=make_chunk_id(doc_id, len(chunks)), doc_id=doc_id, ticker=ticker,
                                quarter=quarter, doc_type="transcript",
                                section=(part + " - " + speaker)[:SECTION_MAX_CHARS], page=None,
                                is_table=False, text=speaker + ": " + piece))
    return chunks


def chunk_document(path: Path, doc_id: str, ticker: str, quarter: str, doc_type: str) -> list[Chunk]:
    if path.suffix.lower() in (".txt", ".md") and doc_type != "transcript":
        return chunks_for_document(path, doc_id, ticker, quarter, doc_type)
    if doc_type == "transcript":
        return chunk_transcript(path, doc_id, ticker, quarter)
    return chunk_html(path, doc_id, ticker, quarter, doc_type)
