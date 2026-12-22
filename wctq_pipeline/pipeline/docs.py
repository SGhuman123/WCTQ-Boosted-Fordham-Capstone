"""
Stage 1 support: find the documents for a bank-quarter and cut them into
chunks in the shared chunk format.

The chunker here is an INTERIM fallback so the other stages can run before
Aryan's retrieval layer (task 6.1) is ready. If wctq_pipeline/retrieval/search.py
exists and exposes search(...), find_chunks() uses it instead of the keyword
fallback. Both return Chunk objects, so nothing downstream changes.
"""
import csv
import json
import re
import warnings
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag, XMLParsedAsHTMLWarning

from wctq_pipeline import settings
from wctq_pipeline.pipeline.periods import quarter_end
from wctq_pipeline.schemas.chunk import Chunk

MAX_CHUNK_CHARS = 4000
# 10-Qs are inline XBRL; the HTML parser reads them fine.
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
BLOCK_TAGS = ["p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6"]


# ---------------------------------------------------------------- locating documents
def _local_path(manifest_path: str) -> Path:
    """The manifest stores absolute paths from the machine that downloaded the
    files. Rebuild the path under this machine's DATA_ROOT. A relative path
    (the Boosted deck manifest stores text_path relative to the data folder)
    is read from DATA_ROOT, not from the current directory, so the pipeline
    finds the decks wherever it is started from (fix after the frozen run,
    29 Nov; see docs/freeze_checklist.md)."""
    marker = "/wctq_banks/"
    i = manifest_path.find(marker)
    if i >= 0:
        return settings.DATA_ROOT / manifest_path[i + len(marker):]
    path = Path(manifest_path)
    return path if path.is_absolute() else settings.DATA_ROOT / path


def _read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def find_documents(ticker: str, quarter: str) -> dict:
    """Return {doc_type: {"doc_id", "path", "filing_date", ...}} for one bank-quarter.
    Missing document types are simply absent from the dict."""
    manifest = _read_csv(settings.MANIFEST)
    by_id = {}
    for row in manifest:
        by_id[row["doc_id"]] = row

    found = {}
    exhibits = _read_csv(settings.EXHIBIT_MAP)

    # Release and supplement: exhibits of the Item 2.02 (results) 8-K for this quarter.
    for row in exhibits:
        if row["ticker"] != ticker or row["quarter"] != quarter:
            continue
        if "2.02" not in row["items"]:
            continue
        if row["role"] in ("release", "supplement") and row["role"] not in found:
            m = by_id[row["doc_id"]]
            found[row["role"]] = {"doc_id": row["doc_id"], "path": _local_path(m["path"]),
                                  "filing_date": m["filing_date"],
                                  "acceptance_time": m["acceptance_time"],
                                  "source": "edgar"}

    # Deck: filed the same day as the release (excludes investor-day decks).
    if "release" in found:
        for row in exhibits:
            if row["ticker"] == ticker and row["quarter"] == quarter and row["role"] == "deck":
                if row["filing_date"] == found["release"]["filing_date"] and "deck" not in found:
                    m = by_id[row["doc_id"]]
                    found["deck"] = {"doc_id": row["doc_id"], "path": _local_path(m["path"]),
                                     "filing_date": m["filing_date"],
                                     "acceptance_time": m["acceptance_time"],
                                     "source": "edgar"}

    # 10-Q (or 10-K for Q4) for the quarter end.
    end = quarter_end(quarter)
    form = "10-K" if quarter.endswith("Q4") else "10-Q"
    for row in manifest:
        if row["ticker"] == ticker and row["doc_type"] == form and row["report_date"] == end:
            key = "10k" if form == "10-K" else "10q"
            found[key] = {"doc_id": row["doc_id"], "path": _local_path(row["path"]),
                          "filing_date": row["filing_date"],
                          "acceptance_time": row["acceptance_time"],
                          "source": "edgar"}
            break

    # Transcript: a source folder under raw/restricted/transcripts, files named
    # <TICKER>_<QUARTER>_<call date>.txt. Sources are tried in
    # settings.TRANSCRIPT_SOURCES order.
    for path in sorted(settings.TRANSCRIPTS.glob("**/" + ticker + "_" + quarter + "_*"), key=_source_rank):
        if path.suffix.lower() not in (".txt", ".md"):
            continue          # PDFs need converting first; not handled in the skeleton
        source = _source_of(path)
        found["transcript"] = {"doc_id": path.stem + "_" + source, "path": path,
                               "filing_date": "", "acceptance_time": "",
                               "source": source}
        break

    # Boosted / Stuart company presentations (non-EDGAR). Used as the pipeline
    # "deck" only when no same-day EDGAR deck is already present, so two copies
    # of the same slides are not both sent to the model. Always recorded when
    # both exist (alt_source / alt_doc_id) for the coverage report.
    boosted = _boosted_deck(ticker, quarter)
    if boosted:
        if "deck" not in found:
            found["deck"] = boosted
        else:
            found["deck"]["alt_source"] = boosted["source"]
            found["deck"]["alt_doc_id"] = boosted["doc_id"]
    return found


def _boosted_deck(ticker: str, quarter: str) -> dict | None:
    """The converted Boosted presentation for this bank-quarter, if any.

    kind=report files are not used as the earnings deck. Missing text files
    (PDFs logged but not yet converted) are ignored here; the coverage script
    reports them as received-but-not-converted.
    """
    path = settings.BOOSTED_DECKS_MANIFEST
    if not path.exists():
        return None
    for row in _read_csv(path):
        if row.get("ticker") != ticker or row.get("quarter") != quarter:
            continue
        if row.get("kind") != "deck":
            continue
        text = (row.get("text_path") or "").strip()
        if text == "":
            continue
        text_path = _local_path(text)
        if not text_path.exists():
            continue
        return {"doc_id": row["doc_id"], "path": text_path,
                "filing_date": row.get("filing_date", ""),
                "acceptance_time": "", "source": "boosted"}
    return None


# ---------------------------------------------------------------- HTML chunking
def _clean_cells(cells: list[str]) -> list[str]:
    """EDGAR tables put '$', ')' and '%' in cells of their own. Glue them back
    onto the number so '(1,234)' and '5.2%' stay whole."""
    out = []
    for c in cells:
        c = c.replace("\xa0", " ").strip()
        if c == "" or c == "$":
            continue
        if c in (")", "%", ")%", "%)", "bps", "bp") and len(out) > 0:
            out[-1] = out[-1] + c
            continue
        out.append(c)
    return out


def _table_rows(table: Tag) -> list[str]:
    rows = []
    for tr in table.find_all("tr"):
        cells = []
        for td in tr.find_all(["td", "th"]):
            cells.append(td.get_text(" ", strip=True))
        cells = _clean_cells(cells)
        if len(cells) > 0:
            rows.append(" | ".join(cells))
    return rows


def _has_page_break(el: Tag, where: str) -> bool:
    style = (el.get("style") or "").replace(" ", "").lower()
    return ("page-break-" + where + ":always") in style or ("break-" + where + ":page") in style


def _is_heading(text: str) -> bool:
    if len(text) == 0 or len(text) > 120:
        return False
    letters = re.sub(r"[^A-Za-z]", "", text)
    return len(letters) > 3 and letters.upper() == letters


class _HtmlChunker:
    def __init__(self, doc_id, ticker, quarter, doc_type):
        self.doc_id = doc_id
        self.ticker = ticker
        self.quarter = quarter
        self.doc_type = doc_type
        self.page = 1
        self.section = ""
        self.buffer = []
        self.buffer_page = 1
        self.chunks = []

    def _add(self, text, is_table, page):
        n = len(self.chunks)
        self.chunks.append(Chunk(chunk_id=self.doc_id + "#" + str(n).zfill(4), doc_id=self.doc_id,
                                 ticker=self.ticker, quarter=self.quarter, doc_type=self.doc_type,
                                 section=self.section[:150], page=str(page), is_table=is_table,
                                 text=text))

    def flush(self):
        if len(self.buffer) > 0:
            self._add("\n".join(self.buffer), False, self.buffer_page)
        self.buffer = []

    def paragraph(self, text):
        if _is_heading(text):
            self.flush()
            self.section = text
        if len(self.buffer) == 0:
            self.buffer_page = self.page
        size = 0
        for b in self.buffer:
            size = size + len(b)
        if size + len(text) > MAX_CHUNK_CHARS:
            self.flush()
            self.buffer_page = self.page
        self.buffer.append(text)

    def table(self, rows):
        self.flush()
        if len(rows) == 0:
            return
        # A table goes in one chunk if it fits. Otherwise split between rows,
        # repeating the first two rows (column headers) in each part.
        total = 0
        for r in rows:
            total = total + len(r) + 1
        if total <= MAX_CHUNK_CHARS:
            self._add("\n".join(rows), True, self.page)
            return
        header = rows[:2]
        part = list(header)
        part_size = 0
        for r in header:
            part_size = part_size + len(r) + 1
        for r in rows[2:]:
            if part_size + len(r) + 1 > MAX_CHUNK_CHARS and len(part) > len(header):
                self._add("\n".join(part), True, self.page)
                part = list(header)
                part_size = 0
                for h in header:
                    part_size = part_size + len(h) + 1
            part.append(r)
            part_size = part_size + len(r) + 1
        if len(part) > len(header):
            self._add("\n".join(part), True, self.page)

    def walk(self, el):
        if isinstance(el, NavigableString):
            return
        if not isinstance(el, Tag):
            return
        if el.name in ("script", "style", "head", "title"):
            return
        if el.name == "hr" or _has_page_break(el, "before"):
            self.page = self.page + 1
        if el.name == "table":
            self.table(_table_rows(el))
        elif el.name in BLOCK_TAGS and el.find(BLOCK_TAGS + ["table"]) is None:
            text = el.get_text(" ", strip=True).replace("\xa0", " ")
            text = re.sub(r"\s+", " ", text)
            if text != "":
                self.paragraph(text)
        else:
            for child in el.children:
                self.walk(child)
        if _has_page_break(el, "after"):
            self.page = self.page + 1


def chunk_html(path: Path, doc_id: str, ticker: str, quarter: str, doc_type: str) -> list[Chunk]:
    with open(path, "rb") as f:
        soup = BeautifulSoup(f.read(), "lxml")
    c = _HtmlChunker(doc_id, ticker, quarter, doc_type)
    root = soup.body if soup.body is not None else soup
    for child in root.children:
        c.walk(child)
    c.flush()
    return c.chunks


# ---------------------------------------------------------------- transcript chunking
SPEAKER_LINE = re.compile(r"^([A-Z][A-Za-z.\-' ]{1,60}):\s+(.*)$")


def _source_of(path: Path) -> str:
    """hf_kurry/JPM/JPM_2024Q3_....txt -> 'hf_kurry'."""
    return path.parent.parent.name if path.parent.name.isupper() else path.parent.name


def _source_rank(path: Path):
    source = _source_of(path)
    order = settings.TRANSCRIPT_SOURCES
    return (order.index(source) if source in order else len(order), str(path))


def chunk_transcript(path: Path, doc_id: str, ticker: str, quarter: str) -> list[Chunk]:
    """One chunk per speaker turn (long turns split on sentence ends).
    Section = 'prepared_remarks - <speaker>' or 'qa - <speaker>'."""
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
    turn_number = 0
    for speaker, text in turns:
        turn_number = turn_number + 1
        # Q&A starts at the first Operator turn after the opening one that
        # mentions a question.
        if part == "prepared_remarks" and speaker.lower() == "operator" and turn_number > 1:
            if "question" in text.lower():
                part = "qa"
        pieces = []
        if len(text) <= MAX_CHUNK_CHARS:
            pieces.append(text)
        else:
            current = ""
            for sentence in re.split(r"(?<=[.?!])\s+", text):
                if len(current) + len(sentence) + 1 > MAX_CHUNK_CHARS and current != "":
                    pieces.append(current)
                    current = ""
                current = (current + " " + sentence).strip()
            if current != "":
                pieces.append(current)
        for p in pieces:
            n = len(chunks)
            chunks.append(Chunk(chunk_id=doc_id + "#" + str(n).zfill(4), doc_id=doc_id, ticker=ticker,
                                quarter=quarter, doc_type="transcript", section=part + " - " + speaker,
                                page=None, is_table=False, text=speaker + ": " + p))
    return chunks


# ---------------------------------------------------------------- plain text (converted decks)
def chunk_plain_text(path: Path, doc_id: str, ticker: str, quarter: str, doc_type: str) -> list[Chunk]:
    """Page-aware chunks from a UTF-8 text file. Page breaks are form feeds
    (pdftotext -layout writes one per PDF page)."""
    raw = path.read_text(encoding="utf-8")
    pages = raw.split("")
    chunks = []
    for i, page in enumerate(pages, start=1):
        page = page.replace(" ", " ")
        paras = [re.sub(r"[ 	]+", " ", p).strip() for p in re.split(r"\n\s*\n", page)]
        paras = [p for p in paras if p]
        if not paras and page.strip():
            paras = [page.strip()]
        buf = ""
        for para in paras:
            candidate = (buf + "\n\n" + para).strip() if buf else para
            if buf and len(candidate) > MAX_CHUNK_CHARS:
                n = len(chunks)
                chunks.append(Chunk(chunk_id=doc_id + "#" + str(n).zfill(4), doc_id=doc_id,
                                    ticker=ticker, quarter=quarter, doc_type=doc_type,
                                    section="", page=str(i), is_table=False, text=buf))
                buf = para
            else:
                buf = candidate
            while len(buf) > MAX_CHUNK_CHARS:
                n = len(chunks)
                chunks.append(Chunk(chunk_id=doc_id + "#" + str(n).zfill(4), doc_id=doc_id,
                                    ticker=ticker, quarter=quarter, doc_type=doc_type,
                                    section="", page=str(i), is_table=False,
                                    text=buf[:MAX_CHUNK_CHARS]))
                buf = buf[MAX_CHUNK_CHARS:]
        if buf:
            n = len(chunks)
            chunks.append(Chunk(chunk_id=doc_id + "#" + str(n).zfill(4), doc_id=doc_id,
                                ticker=ticker, quarter=quarter, doc_type=doc_type,
                                section="", page=str(i), is_table=False, text=buf))
    return chunks


def chunks_for_document(path: Path, doc_id: str, ticker: str, quarter: str, doc_type: str) -> list[Chunk]:
    if doc_type == "transcript":
        return chunk_transcript(path, doc_id, ticker, quarter)
    if path.suffix.lower() in (".txt", ".md"):
        return chunk_plain_text(path, doc_id, ticker, quarter, doc_type)
    return chunk_html(path, doc_id, ticker, quarter, doc_type)


# ---------------------------------------------------------------- all chunks for a bank-quarter
def load_chunks(ticker: str, quarter: str, doc_types: list[str]) -> tuple[list[Chunk], dict]:
    """Chunk every available document of the requested types. Chunks are
    cached under cache/chunks/ (not in git: transcript text is licensed)."""
    docs = find_documents(ticker, quarter)
    out = []
    cache_dir = settings.CACHE / "chunks"
    cache_dir.mkdir(parents=True, exist_ok=True)
    for doc_type in doc_types:
        if doc_type not in docs:
            continue
        d = docs[doc_type]
        cache_file = cache_dir / (d["doc_id"] + ".jsonl")
        chunks = []
        if cache_file.exists():
            with open(cache_file, encoding="utf-8") as f:
                for line in f:
                    chunks.append(Chunk.model_validate_json(line))
        else:
            chunks = chunks_for_document(d["path"], d["doc_id"], ticker, quarter, doc_type)
            with open(cache_file, "w", encoding="utf-8") as f:
                for c in chunks:
                    f.write(c.model_dump_json() + "\n")
        out.extend(chunks)
    return out, docs


# ---------------------------------------------------------------- search
def _keyword_search(chunks: list[Chunk], query: str, k: int) -> list[Chunk]:
    words = []
    for w in re.findall(r"[a-z0-9]+", query.lower()):
        if len(w) > 2:
            words.append(w)
    scored = []
    for c in chunks:
        text = c.text.lower()
        score = 0
        for w in words:
            score = score + text.count(w)
        if score > 0:
            scored.append((score, c.chunk_id, c))
    scored.sort(key=lambda t: (-t[0], t[1]))
    result = []
    for t in scored[:k]:
        result.append(t[2])
    return result


def find_chunks(query: str, ticker: str, quarter: str, doc_types: list[str], k: int = 8) -> list[Chunk]:
    """Aryan's search if it exists, else keyword search over the interim chunks."""
    try:
        from wctq_pipeline.retrieval.search import search  # Aryan, task 6.1
    except ImportError:
        search = None
    if search is not None:
        return search(query, ticker, quarter, doc_types=doc_types, k=k)
    chunks, _ = load_chunks(ticker, quarter, doc_types)
    return _keyword_search(chunks, query, k)


def save_doc_list(ticker: str, quarter: str, path: Path) -> dict:
    docs = find_documents(ticker, quarter)
    printable = {}
    for k in docs:
        item = {"doc_id": docs[k]["doc_id"], "filing_date": docs[k]["filing_date"],
                "acceptance_time": docs[k]["acceptance_time"]}
        if docs[k].get("source"):
            item["source"] = docs[k]["source"]
        if docs[k].get("alt_doc_id"):
            item["alt_source"] = docs[k].get("alt_source", "")
            item["alt_doc_id"] = docs[k]["alt_doc_id"]
        printable[k] = item
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(printable, f, indent=2)
    return docs
