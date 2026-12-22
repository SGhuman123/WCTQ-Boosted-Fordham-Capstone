"""Readable consensus provenance shared by the card and comparison stages."""


def consensus_labels(cons: dict, ticker: str) -> tuple[str, str]:
    """Return (display label, citation document id), preserving vendor ticker.

    Keep cons["source"] unchanged as machine-readable file provenance. The
    Bloomberg loader currently stores its short ticker in ibes_ticker too.
    """
    raw_source = str(cons.get("source", "")).casefold()
    vendor_ticker = cons.get("ibes_ticker") or ticker
    if raw_source.startswith(("bloomberg", "bbg_")):
        return "Bloomberg", "Bloomberg: " + vendor_ticker
    return "I/B/E/S", "IBES:" + vendor_ticker
