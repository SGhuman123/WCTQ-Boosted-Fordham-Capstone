"""
Search layer (Aryan, task 6.1): proposal v2 Sections 6.2 and 9.

    search(query, ticker, quarter, doc_types=None, k=8) -> list[Chunk]

1. Documents for the bank-quarter are found with pipeline/docs.find_documents
   (release, supplement, deck, 10-Q/10-K, transcript) and cut by
   retrieval/chunker.py into chunks in the shared chunk format.
2. Filter first: bank, quarter, doc_type, and optionally section (substring)
   and table/non-table.
3. Rank the remaining chunks by sentence-embedding similarity (FAISS inner
   product on normalised vectors). method="hybrid" fuses the embedding ranks
   with BM25 ranks (reciprocal rank fusion), which helps exact terms such as
   "CET1" or "SLR". If the embedding model cannot be loaded, BM25 is used and a
   warning is printed once.

Index files go to wctq_pipeline/index/ (in .gitignore: chunks hold transcript
text, which is licensed). Each document has its chunks.jsonl, meta.json (source
sha256, chunker version) and one embeddings file per model; they are rebuilt
automatically when the source file, the chunker or the model changes.

Test banks are sealed (task split 4.1): search refuses them unless
allow_test_banks=True, which only the frozen held-out run may pass.

CLI (from the repository root):

    python -m wctq_pipeline.retrieval.search "full-year NII guidance" --ticker JPM --quarter 2024Q3
    python -m wctq_pipeline.retrieval.search --build --ticker JPM --quarter 2024Q3 --validate
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np

from wctq_pipeline import settings
from wctq_pipeline.pipeline.docs import find_documents
from wctq_pipeline.retrieval.chunker import CHUNKER_VERSION, chunk_document
from wctq_pipeline.schemas.chunk import Chunk

INDEX_DIR = settings.PIPELINE_DIR / "index"
ALL_DOC_TYPES = ["release", "supplement", "deck", "10q", "10k", "transcript", "other"]
DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
# bge models expect this instruction in front of queries (not passages).
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
RRF_K = 60
METHODS = ("embedding", "hybrid", "bm25")


def model_name() -> str:
    return os.environ.get("WCTQ_EMBED_MODEL", DEFAULT_MODEL)


# ---------------------------------------------------------------- embeddings
class _Embedder:
    """Lazy wrapper around sentence-transformers. None of this runs for BM25."""
    _instance = None
    _failed = False

    @classmethod
    def get(cls):
        if cls._instance is None and not cls._failed:
            try:
                from sentence_transformers import SentenceTransformer
                cls._instance = SentenceTransformer(model_name())
            except Exception as e:  # no package, no network, no cached model
                cls._failed = True
                print("[retrieval] embedding model unavailable (" + type(e).__name__ + "); using BM25",
                      file=sys.stderr)
        return cls._instance


def embedding_text(c: Chunk) -> str:
    """What gets embedded: doc type and section give the passage its context."""
    return "[" + c.doc_type + " | " + c.section + "] " + c.text


def _encode(texts: list[str], is_query: bool) -> np.ndarray:
    model = _Embedder.get()
    if model is None:
        raise RuntimeError("no embedding model")
    if is_query and "bge" in model_name().lower():
        texts = [BGE_QUERY_PREFIX + t for t in texts]
    vecs = model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vecs, dtype="float32")


# ---------------------------------------------------------------- BM25
_TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def bm25_scores(query: str, docs: list[str], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    """Okapi BM25 over the filtered candidates only (corpus statistics come from
    the same bank-quarter slice the query is restricted to)."""
    toks = [tokenize(d) for d in docs]
    n = len(toks)
    if n == 0:
        return np.zeros(0)
    avgdl = sum(len(t) for t in toks) / n or 1.0
    df = {}
    for t in toks:
        for w in set(t):
            df[w] = df.get(w, 0) + 1
    q = list(dict.fromkeys(tokenize(query)))
    scores = np.zeros(n)
    for i, t in enumerate(toks):
        if not t:
            continue
        tf = {}
        for w in t:
            tf[w] = tf.get(w, 0) + 1
        s = 0.0
        for w in q:
            f = tf.get(w, 0)
            if f == 0:
                continue
            idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
            s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avgdl))
        scores[i] = s
    return scores


# ---------------------------------------------------------------- index
def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _doc_dir(ticker: str, doc_id: str) -> Path:
    return INDEX_DIR / ticker / doc_id


def _model_slug() -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", model_name()).strip("_")


def doc_chunks(ticker: str, quarter: str, doc_type: str, doc: dict, rebuild: bool = False) -> list[Chunk]:
    """Chunks of one document, from the index if it is current, else rebuilt."""
    d = _doc_dir(ticker, doc["doc_id"])
    meta_file = d / "meta.json"
    chunk_file = d / "chunks.jsonl"
    sha = _sha256(Path(doc["path"]))
    if not rebuild and meta_file.exists() and chunk_file.exists():
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        if meta.get("sha256") == sha and meta.get("chunker") == CHUNKER_VERSION and meta.get("quarter") == quarter:
            with open(chunk_file, encoding="utf-8") as f:
                return [Chunk.model_validate_json(line) for line in f]
    chunks = chunk_document(Path(doc["path"]), doc["doc_id"], ticker, quarter, doc_type)
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("emb_*.npy"):
        old.unlink()                           # embeddings belong to the old chunks
    with open(chunk_file, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(c.model_dump_json() + "\n")
    meta_file.write_text(json.dumps({"doc_id": doc["doc_id"], "ticker": ticker, "quarter": quarter,
                                     "doc_type": doc_type, "sha256": sha, "chunker": CHUNKER_VERSION,
                                     "n_chunks": len(chunks)}, indent=1), encoding="utf-8")
    return chunks


def doc_embeddings(ticker: str, doc_id: str, chunks: list[Chunk]) -> np.ndarray:
    f = _doc_dir(ticker, doc_id) / ("emb_" + _model_slug() + ".npy")
    if f.exists():
        vecs = np.load(f)
        if vecs.shape[0] == len(chunks):
            return vecs
    vecs = _encode([embedding_text(c) for c in chunks], is_query=False)
    f.parent.mkdir(parents=True, exist_ok=True)
    np.save(f, vecs)
    return vecs


def _check_sealing(ticker: str, allow_test_banks: bool) -> None:
    if ticker in settings.TEST and not allow_test_banks:
        raise PermissionError(ticker + " is a held-out test bank; search only runs on it in the frozen held-out run")


def load_chunks(ticker: str, quarter: str, doc_types: list[str] | None = None,
                allow_test_banks: bool = False, rebuild: bool = False) -> tuple[list[Chunk], dict]:
    """Every chunk of the requested document types for one bank-quarter, plus the
    document dict from find_documents. Same signature as pipeline/docs.load_chunks
    so the pipeline can switch to this chunker with a one-line import change."""
    ticker = ticker.upper()
    quarter = quarter.upper()
    _check_sealing(ticker, allow_test_banks)
    docs = find_documents(ticker, quarter)
    wanted = ALL_DOC_TYPES if doc_types is None else doc_types
    out = []
    for doc_type in wanted:
        if doc_type in docs:
            out.extend(doc_chunks(ticker, quarter, doc_type, docs[doc_type], rebuild=rebuild))
    return out, docs


def build_index(ticker: str, quarter: str, doc_types: list[str] | None = None,
                rebuild: bool = False, allow_test_banks: bool = False, embed: bool = True) -> dict:
    """Chunk (and embed) every document of a bank-quarter ahead of time.
    Returns {doc_type: number of chunks}."""
    chunks, docs = load_chunks(ticker, quarter, doc_types, allow_test_banks, rebuild)
    counts = {}
    for c in chunks:
        counts[c.doc_type] = counts.get(c.doc_type, 0) + 1
    if embed and _Embedder.get() is not None:
        by_doc = {}
        for c in chunks:
            by_doc.setdefault(c.doc_id, []).append(c)
        for doc_id, cs in by_doc.items():
            doc_embeddings(ticker.upper(), doc_id, cs)
    return counts


# ---------------------------------------------------------------- search
def _rank_desc(scores: np.ndarray, ids: list[str]) -> list[int]:
    """Indices sorted by score (high first), ties broken by chunk_id so results
    are deterministic."""
    return sorted(range(len(ids)), key=lambda i: (-float(scores[i]), ids[i]))


def _embedding_scores(query: str, ticker: str, cands: list[Chunk]) -> np.ndarray:
    import faiss
    by_doc = {}
    for i, c in enumerate(cands):
        by_doc.setdefault(c.doc_id, []).append(i)
    # Embeddings are stored per document over all its chunks; pick the rows of the candidates.
    rows = [None] * len(cands)
    for doc_id, idxs in by_doc.items():
        full = _doc_full_chunks(ticker, doc_id)
        vecs = doc_embeddings(ticker, doc_id, full)
        pos = {c.chunk_id: j for j, c in enumerate(full)}
        for i in idxs:
            rows[i] = vecs[pos[cands[i].chunk_id]]
    mat = np.vstack(rows).astype("float32")
    index = faiss.IndexFlatIP(mat.shape[1])
    index.add(mat)
    q = _encode([query], is_query=True)
    sims, order = index.search(q, len(cands))
    scores = np.zeros(len(cands), dtype="float32")
    for s, j in zip(sims[0], order[0]):
        if j >= 0:
            scores[j] = s
    return scores


def _doc_full_chunks(ticker: str, doc_id: str) -> list[Chunk]:
    with open(_doc_dir(ticker, doc_id) / "chunks.jsonl", encoding="utf-8") as f:
        return [Chunk.model_validate_json(line) for line in f]


def search_with_scores(query: str, ticker: str, quarter: str, doc_types: list[str] | None = None,
                       k: int = 8, section: str | None = None, is_table: bool | None = None,
                       method: str | None = None, allow_test_banks: bool = False) -> list[tuple[Chunk, float]]:
    """Like search(), but returns (chunk, score) pairs. For hybrid the score is
    the fused RRF score; for embedding it is cosine similarity; for bm25 the
    BM25 score."""
    if method is None:
        method = os.environ.get("WCTQ_SEARCH_METHOD", "embedding")
    if method not in METHODS:
        raise ValueError("method must be one of " + ", ".join(METHODS))
    ticker = ticker.upper()
    chunks, _ = load_chunks(ticker, quarter, doc_types, allow_test_banks)
    cands = []
    for c in chunks:
        if section is not None and section.lower() not in c.section.lower():
            continue
        if is_table is not None and c.is_table != is_table:
            continue
        cands.append(c)
    if len(cands) == 0 or k <= 0:
        return []
    ids = [c.chunk_id for c in cands]
    if method != "bm25" and _Embedder.get() is None:
        method = "bm25"
    if method == "bm25":
        scores = bm25_scores(query, [embedding_text(c) for c in cands])
        order = [i for i in _rank_desc(scores, ids) if scores[i] > 0]
        return [(cands[i], float(scores[i])) for i in order[:k]]
    emb = _embedding_scores(query, ticker, cands)
    if method == "embedding":
        return [(cands[i], float(emb[i])) for i in _rank_desc(emb, ids)[:k]]
    bm = bm25_scores(query, [embedding_text(c) for c in cands])
    fused = np.zeros(len(cands))
    for rank, i in enumerate(_rank_desc(emb, ids)):
        fused[i] += 1.0 / (RRF_K + rank + 1)
    for rank, i in enumerate(_rank_desc(bm, ids)):
        if bm[i] > 0:
            fused[i] += 1.0 / (RRF_K + rank + 1)
    return [(cands[i], float(fused[i])) for i in _rank_desc(fused, ids)[:k]]


def search(query: str, ticker: str, quarter: str, doc_types: list[str] | None = None, k: int = 8,
           *, section: str | None = None, is_table: bool | None = None, method: str | None = None,
           allow_test_banks: bool = False) -> list[Chunk]:
    """The function the pipeline calls (docs/shared_formats.md section 2).
    Returns up to k chunks of one bank-quarter, best first."""
    return [c for c, _ in search_with_scores(query, ticker, quarter, doc_types, k, section, is_table,
                                             method, allow_test_banks)]


# ---------------------------------------------------------------- format check
CHUNK_ID = re.compile(r"^(?P<doc>.+)#(?P<n>\d{4,})$")


def validate_chunks(chunks: list[Chunk], schema_check: bool = True) -> list[str]:
    """Check chunks against the shared format. Returns a list of problems
    (empty means valid): pydantic model, JSON Schema in schemas/json/,
    chunk_id = <doc_id>#<running number> and unique, page set for paged
    documents and empty for transcripts, table chunks one row per line."""
    problems = []
    validator = None
    if schema_check:
        try:
            import jsonschema
            schema_path = settings.PIPELINE_DIR / "schemas" / "json" / "chunk.schema.json"
            validator = jsonschema.Draft202012Validator(json.loads(schema_path.read_text(encoding="utf-8")))
        except ImportError:
            problems.append("note: jsonschema not installed, JSON Schema check skipped")
    seen = set()
    for c in chunks:
        data = c.model_dump(mode="json")
        try:
            Chunk.model_validate(data)
        except Exception as e:
            problems.append(c.chunk_id + ": pydantic " + str(e)[:200])
        if validator is not None:
            for err in validator.iter_errors(data):
                problems.append(c.chunk_id + ": schema " + err.message[:200])
        m = CHUNK_ID.match(c.chunk_id)
        if m is None or m.group("doc") != c.doc_id:
            problems.append(c.chunk_id + ": chunk_id is not <doc_id>#<number>")
        if c.chunk_id in seen:
            problems.append(c.chunk_id + ": duplicate chunk_id")
        seen.add(c.chunk_id)
        if c.text.strip() == "":
            problems.append(c.chunk_id + ": empty text")
        if c.doc_type == "transcript":
            if c.page not in (None, ""):
                problems.append(c.chunk_id + ": transcript chunk has a page")
            if not (c.section.startswith("prepared_remarks - ") or c.section.startswith("qa - ")):
                problems.append(c.chunk_id + ": transcript section is not prepared_remarks/qa - <speaker>")
        elif c.page in (None, ""):
            problems.append(c.chunk_id + ": paged document without page")
    return [p for p in problems if not p.startswith("note:")] + [p for p in problems if p.startswith("note:")]


# ---------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="Search one bank-quarter's documents (shared chunk format).")
    ap.add_argument("query", nargs="?", help="search text; omit with --build")
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--quarter", required=True, help="e.g. 2024Q3")
    ap.add_argument("--doc-types", default="", help="comma list: release,supplement,deck,10q,10k,transcript")
    ap.add_argument("-k", type=int, default=8)
    ap.add_argument("--section", default=None, help="keep chunks whose section contains this text")
    ap.add_argument("--tables", choices=["only", "exclude"], default=None)
    ap.add_argument("--method", choices=METHODS, default=None, help="default: embedding (env WCTQ_SEARCH_METHOD)")
    ap.add_argument("--build", action="store_true", help="chunk and embed the bank-quarter now")
    ap.add_argument("--rebuild", action="store_true", help="ignore the cached index")
    ap.add_argument("--validate", action="store_true", help="check every chunk against the shared format")
    ap.add_argument("--json", action="store_true", help="print results as JSON lines (full chunks)")
    ap.add_argument("--preview", type=int, default=160, help="characters of text to show (0 = none)")
    ap.add_argument("--frozen-heldout-run", action="store_true")
    args = ap.parse_args(argv)
    doc_types = [t.strip() for t in args.doc_types.split(",") if t.strip()] or None
    allow = args.frozen_heldout_run

    if args.build or args.rebuild:
        counts = build_index(args.ticker, args.quarter, doc_types, rebuild=args.rebuild, allow_test_banks=allow)
        print("indexed", args.ticker.upper(), args.quarter.upper(), json.dumps(counts))
    if args.validate:
        chunks, _ = load_chunks(args.ticker, args.quarter, doc_types, allow)
        problems = validate_chunks(chunks)
        real = [p for p in problems if not p.startswith("note:")]
        print("validated", len(chunks), "chunks:", "OK" if not real else str(len(real)) + " problems")
        for p in problems[:50]:
            print("  ", p)
        if real:
            sys.exit(1)
    if args.query:
        is_table = None if args.tables is None else args.tables == "only"
        results = search_with_scores(args.query, args.ticker, args.quarter, doc_types, args.k, args.section,
                                     is_table, args.method, allow)
        for c, s in results:
            if args.json:
                d = c.model_dump(mode="json")
                d["score"] = round(s, 6)
                print(json.dumps(d, ensure_ascii=False))
            else:
                line = "%.4f  %s  [%s | p%s%s]" % (s, c.chunk_id, c.section[:60], c.page or "-",
                                                   " | table" if c.is_table else "")
                print(line)
                if args.preview > 0:
                    print("        " + c.text[:args.preview].replace("\n", " / "))
    elif not (args.build or args.rebuild or args.validate):
        ap.error("give a query, or --build / --validate")


if __name__ == "__main__":
    main()
