"""
Stage 2: extraction to schema. The model reads chunks and fills
ExtractionResult; every item keeps its verbatim quote and chunk_id.

The skeleton reads whole documents in batches (release, supplement, deck,
transcript). The 10-Q is about 900k characters for JPM, so it is left for
the retrieval layer (targeted queries) rather than read in full.
"""
import json

from wctq_pipeline import settings
from wctq_pipeline.pipeline import llm
from wctq_pipeline.retrieval.search import load_chunks  # Aryan's chunker, so chunk_ids match search
from wctq_pipeline.pipeline.periods import quarter_end
from wctq_pipeline.schemas.chunk import chunk_to_prompt
from wctq_pipeline.schemas.extraction import KPI_KEYS, ExtractionResult

EXTRACT_DOC_TYPES = ["release", "supplement", "deck", "transcript"]
PROMPT_FILE = "extract_v1.md"


def _batches(chunks, max_chars):
    batches = []
    current = []
    size = 0
    for c in chunks:
        n = len(c.text) + 120
        if size + n > max_chars and len(current) > 0:
            batches.append(current)
            current = []
            size = 0
        current.append(c)
        size = size + n
    if len(current) > 0:
        batches.append(current)
    return batches


def _extract_batch(task: str, header: str, batch) -> list:
    """Extract one batch. If the answer is cut off, split the batch in half and
    extract each half. Returns a list of ExtractionResult (empty on refusal)."""
    body = []
    for c in batch:
        body.append(chunk_to_prompt(c))
    try:
        result = llm.parse(task, settings.MODEL_EXTRACT, PROMPT_FILE, header + "\n\n".join(body),
                           ExtractionResult)
    except llm.OutputTooLong:
        if len(batch) == 1:
            print("  cut off even for a single chunk, recorded as a gap:", batch[0].chunk_id)
            return []
        half = len(batch) // 2
        print("  " + task + ": answer cut off, splitting into two halves")
        return (_extract_batch(task + " a", header, batch[:half])
                + _extract_batch(task + " b", header, batch[half:]))
    if result is None:
        print("  refused:", task, "(recorded as a gap)")
        return []
    print("  " + task + ": " + str(len(result.metrics)) + " metrics, " + str(len(result.guidance))
          + " guidance, " + str(len(result.statements)) + " statements, "
          + str(len(result.questions)) + " questions")
    return [result]


DEFAULT_QUERY_CONFIG = settings.PIPELINE_DIR / "retrieval" / "metric_queries_v1.csv"


def load_query_config(path=None) -> list[dict]:
    """Versioned per-item retrieval queries (item_id, name, query, doc_types, k, method, and an
    optional section: a substring filter on chunk.section, e.g. "prepared_remarks - " or "qa - "
    to target one part of the earnings call)."""
    import csv
    with open(path or DEFAULT_QUERY_CONFIG, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["doc_types"] = [d for d in r["doc_types"].split("|") if d]
        r["k"] = int(r["k"])
        r["section"] = (r.get("section") or "").strip()
    return rows


def retrieve_chunks(ticker: str, quarter: str, queries: list[dict], doc_types=None, search_fn=None,
                    k_extra: int = 0, allow_test_banks: bool = False):
    """Run every query for one bank-quarter, dedupe by chunk_id (first hit wins),
    return (chunks in document order, provenance rows: item, rank, doc_id, location)."""
    if search_fn is None:
        from wctq_pipeline.retrieval.search import search as search_fn
    if doc_types is None:
        doc_types = EXTRACT_DOC_TYPES
    seen = {}
    prov = []
    for q in queries:
        types = [d for d in q["doc_types"] if d in doc_types]
        if len(types) == 0:
            continue
        kw = {"method": q.get("method") or None}
        if q.get("section"):
            kw["section"] = q["section"]
        if allow_test_banks:
            kw["allow_test_banks"] = True
        hits = search_fn(q["query"], ticker, quarter, doc_types=types, k=q["k"] + k_extra, **kw)
        for rank, c in enumerate(hits):
            prov.append({"item_id": q["item_id"], "quarter": quarter, "rank": rank + 1, "chunk_id": c.chunk_id,
                         "doc_id": c.doc_id, "doc_type": c.doc_type, "section": c.section, "page": c.page})
            if c.chunk_id not in seen:
                seen[c.chunk_id] = c

    def _order(c):
        n = c.chunk_id.rsplit("#", 1)[-1]
        return (doc_types.index(c.doc_type) if c.doc_type in doc_types else 99, c.doc_id,
                int(n) if n.isdigit() else 0)
    return sorted(seen.values(), key=_order), prov


def extract_quarter(ticker: str, quarter: str, out_dir, doc_types=None, retrieval_queries=None,
                    search_fn=None, k_extra: int = 0, allow_test_banks: bool = False) -> ExtractionResult:
    """retrieval_queries=None (default): read the full documents in batches.
    Otherwise extract only from the deduped top-k chunks of each query; the
    chunks used are kept in extract_quarter.last_chunks for validation."""
    if doc_types is None:
        doc_types = EXTRACT_DOC_TYPES
    if retrieval_queries is None:
        chunks, docs = load_chunks(ticker, quarter, doc_types, allow_test_banks=allow_test_banks)
    else:
        chunks, prov = retrieve_chunks(ticker, quarter, retrieval_queries, doc_types, search_fn, k_extra,
                                       allow_test_banks=allow_test_banks)
        docs = {}
        for c in chunks:
            docs.setdefault(c.doc_type, {"doc_id": c.doc_id})
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / ("retrieved_" + quarter + ".json"), "w", encoding="utf-8") as f:
            json.dump({"n_chunks": len(chunks), "n_chars": sum(len(c.text) for c in chunks),
                       "hits": prov}, f, indent=1)
        extract_quarter.last_chunks = chunks
    merged = ExtractionResult()
    for doc_type in doc_types:
        doc_chunks = []
        for c in chunks:
            if c.doc_type == doc_type:
                doc_chunks.append(c)
        if len(doc_chunks) == 0:
            continue
        batches = _batches(doc_chunks, settings.EXTRACT_BATCH_CHARS)
        b = 0
        for batch in batches:
            b = b + 1
            header = ("Bank: " + ticker + "\nQuarter: " + quarter + " (period end " + quarter_end(quarter) + ")\n"
                      + "Document type: " + doc_type + " (doc_id " + docs[doc_type]["doc_id"] + ")\n"
                      + "Part " + str(b) + " of " + str(len(batches)) + "\n"
                      + "kpi list: " + ", ".join(KPI_KEYS) + "\n\n")
            task = ("extract " if retrieval_queries is None else "extract-retrieval ") + ticker + " " + quarter + " " + doc_type + " part " + str(b)
            for result in _extract_batch(task, header, batch):
                merged.metrics.extend(result.metrics)
                merged.guidance.extend(result.guidance)
                merged.statements.extend(result.statements)
                merged.questions.extend(result.questions)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / ("extracted_" + quarter + ".json"), "w", encoding="utf-8") as f:
        json.dump(merged.model_dump(mode="json"), f, indent=1)
    return merged


def load_extraction(out_dir, quarter: str):
    path = out_dir / ("extracted_" + quarter + ".json")
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return ExtractionResult.model_validate(json.load(f))
