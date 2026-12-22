# Retrieval layer (Aryan, task 6.1)

`search.search(query, ticker, quarter, doc_types=None, k=8) -> list[Chunk]`: the signature in
`docs/shared_formats.md`. `pipeline/docs.find_chunks` picks it up automatically.

How it works (proposal v2 §6.2, §9):

1. `pipeline/docs.find_documents` locates the release, supplement, deck, 10-Q/10-K and transcript.
2. `chunker.py` cuts each document into shared-format chunks. A chunk never spans two sections or
   pages, paragraphs are kept whole (grouped up to 1,500 chars; a paragraph longer than 2,500 chars
   is split at sentence ends), and table rows are never split (tables over 3,000 chars are split
   between rows, with the header rows repeated). The section is the nearest heading, the table's own
   title, the slide title for decks, or `prepared_remarks|qa - <speaker>` for transcripts. Running
   page headers are skipped, and so is the hidden inline-XBRL header in 10-Qs.
3. Filter by bank, quarter and doc type, plus optional `section=` (substring) and `is_table=`.
4. Rank by `BAAI/bge-small-en-v1.5` sentence embeddings with FAISS inner product (override with
   `WCTQ_EMBED_MODEL`). `method="hybrid"` fuses the embedding and BM25 rankings (RRF), and
   `method="bm25"` is lexical only. If the model can't load, search falls back to BM25.

The index goes in `wctq_pipeline/index/` (git-ignored because it holds transcript text). It rebuilds
itself when the source file, chunker version or model changes. Test banks are refused unless
`allow_test_banks=True` (frozen held-out run only).

```bash
python -m wctq_pipeline.retrieval.search --build --validate --ticker JPM --quarter 2024Q3
python -m wctq_pipeline.retrieval.search "full-year NII outlook" --ticker JPM --quarter 2024Q3 -k 5
python -m wctq_pipeline.retrieval.search "CET1" --ticker JPM --quarter 2024Q3 --doc-types supplement --tables only --json
```

`search.load_chunks` has the same signature as `pipeline/docs.load_chunks`. Extraction and
validation would need to use the same chunker as search for chunk_ids to line up (see open questions).
