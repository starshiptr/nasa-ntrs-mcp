"""NTRS MCP server — search and read NASA Technical Reports Server (NTRS) documents.

Exposes two tools to any MCP client (Claude Code / Claude Desktop):
  - search_ntrs(query, limit) : find public NASA technical reports
  - read_ntrs_doc(id, page)   : fetch the full text of one report, paginated

Backed by the public NTRS API (https://ntrs.nasa.gov) — no auth, no key.
Serves public / unclassified NASA STI only. Do not route ITAR or internal
documents through this server; the corpus is NASA's public collection.
"""
import sys
from io import BytesIO

import httpx
from pypdf import PdfReader
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ntrs")

BASE = "https://ntrs.nasa.gov"
API = f"{BASE}/api/citations"
PAGE_CHARS = 8000    # ~2k tokens per read() — keeps one doc from flooding the model's context
TIMEOUT = 60         # NASA PDFs can be large and slow


def _get(url: str) -> httpx.Response:
    r = httpx.get(url, timeout=TIMEOUT, follow_redirects=True)
    r.raise_for_status()
    return r


@mcp.tool()
def search_ntrs(query: str, limit: int = 10) -> list[dict]:
    """Search the NASA Technical Reports Server (NTRS) for public technical papers.

    Find NASA aerospace and engineering reports by topic, keyword, author, or report
    number (e.g. "turbopump cavitation", "NASA-TM-X-52361"). Returns matches, each
    with an `id` — pass that id to `read_ntrs_doc` to fetch the full text.

    Args:
        query: What to search for. Natural language or keywords.
        limit: Max results to return (default 10, capped at 25).
    """
    limit = max(1, min(limit, 25))
    r = httpx.post(
        f"{API}/search",
        json={"q": query, "page": {"size": limit, "from": 0}},
        timeout=TIMEOUT,
    )
    r.raise_for_status()

    results = []
    for it in r.json().get("results", []):
        authors = [a.get("meta", {}).get("author", {}).get("name")
                   for a in it.get("authorAffiliations", [])]
        pubs = it.get("publications") or []
        year = (pubs[0].get("publicationDate", "")[:4] if pubs
                else it.get("distributionDate", "")[:4])
        results.append({
            "id": it.get("id"),
            "title": (it.get("title") or "").strip(),
            "authors": [a for a in authors if a],
            "year": year,
            # NTRS lists each report number twice (once prefixed "Report Number: ") — dedupe.
            "report_numbers": [n for n in it.get("otherReportNumbers", [])
                               if not n.lower().startswith("report number:")],
            "abstract": (it.get("abstract") or "").strip(),
            "has_fulltext": bool(it.get("downloads")),
        })
    return results


@mcp.tool()
def read_ntrs_doc(id: int, page: int = 1) -> dict:
    """Fetch the full text of one NTRS document by its `id` (from search_ntrs).

    Long reports are split into ~8000-character pages. Read page 1 first; if
    `total_pages` > 1, call again with the next `page` to continue.

    Args:
        id: The document id returned by search_ntrs.
        page: 1-based page of text to return (default 1).
    """
    rec = _get(f"{API}/{id}").json()
    title = (rec.get("title") or "").strip()
    downloads = rec.get("downloads") or []

    if not downloads:
        return {"id": id, "title": title,
                "text": (rec.get("abstract") or "").strip(),
                "note": "No full text available for this record — abstract only."}

    links = downloads[0].get("links", {})
    if links.get("fulltext"):                       # prefer NASA's plain-text OCR — no PDF parsing
        text = _get(BASE + links["fulltext"]).text
    else:                                           # fall back to extracting the PDF
        pdf = _get(BASE + links["pdf"]).content
        text = "\n".join(pg.extract_text() or "" for pg in PdfReader(BytesIO(pdf)).pages)

    text = text.strip()
    total = max(1, (len(text) + PAGE_CHARS - 1) // PAGE_CHARS)
    page = max(1, min(page, total))
    start = (page - 1) * PAGE_CHARS
    return {"id": id, "title": title, "page": page, "total_pages": total,
            "text": text[start:start + PAGE_CHARS]}


def _selftest() -> None:
    """Live round-trip check: search returns hits, read returns paginated text."""
    hits = search_ntrs("combustion instability", limit=3)
    assert hits and hits[0]["id"] and hits[0]["title"], "search returned nothing usable"
    doc = read_ntrs_doc(hits[0]["id"])
    assert doc["text"], "read returned empty text"
    assert 1 <= doc["page"] <= doc["total_pages"], "pagination out of range"
    print(f"OK — round-trip green: {len(hits)} hits; "
          f"read '{doc['title']}' ({doc['total_pages']} pages)")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        _selftest()
    else:
        mcp.run()   # default stdio transport — Claude launches this and talks JSON-RPC over stdin/stdout
