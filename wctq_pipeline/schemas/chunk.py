"""
The chunk format (task 5.2): the shape of each document piece that the
search layer (Aryan, task 6.1) returns and the extraction step reads.

Rules from proposal v2 Section 6.2: chunks follow the document's own
sections, and a table row is never split across chunks.

Search interface the extraction step calls (Aryan's search.py should expose
a function with this signature; pipeline/docs.py has a keyword fallback):

    search(query: str, ticker: str, quarter: str,
           doc_types: list[str] | None = None, k: int = 8) -> list[Chunk]
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field

DocType = Literal["release", "supplement", "deck", "10q", "10k", "transcript", "other"]


class Chunk(BaseModel):
    chunk_id: str = Field(description="unique and stable: <doc_id>#<running number>")
    doc_id: str = Field(description="doc_id from inventory/doc_manifest.csv, or the transcript doc_id")
    ticker: str
    quarter: str = Field(description="calendar quarter the document reports on, e.g. 2024Q3")
    doc_type: DocType
    section: str = Field(default="", description="nearest heading, table title or transcript part")
    page: Optional[str] = Field(default=None, description="page number if the source has pages, else None")
    is_table: bool = False
    text: str = Field(description="chunk text; table rows as 'cell | cell | cell', one row per line")


def chunk_to_prompt(c: Chunk) -> str:
    """How a chunk is shown to the model. The chunk_id is what the model
    cites, and validation looks the quote up inside that chunk."""
    head = ('<chunk id="' + c.chunk_id + '" doc_type="' + c.doc_type + '" section="'
            + c.section.replace('"', "'") + '" page="' + (c.page or "") + '"'
            + (' table="yes"' if c.is_table else "") + ">")
    return head + "\n" + c.text + "\n</chunk>"
