"""
SEC EDGAR full-text search to fetch earnings call transcripts from 8-K filings.
"""
from __future__ import annotations

import re
import requests
from datetime import date, timedelta


_HEADERS = {
    "User-Agent": "EarningsCallSentimentTracker contact@example.com",
    "Accept-Encoding": "gzip, deflate",
}

_EFTS_URL = "https://efts.sec.gov/LATEST/search-index"
_EDGAR_BASE = "https://www.sec.gov"


def _quarter_date_range(year: int, quarter: int):
    """Return (start_date, end_date) strings for an earnings quarter."""
    starts = {1: (1, 1), 2: (4, 1), 3: (7, 1), 4: (10, 1)}
    ends   = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}
    # Earnings calls typically happen 2-6 weeks after quarter end,
    # so we search from the quarter end through ~60 days later.
    q_end = date(year, ends[quarter][0], ends[quarter][1])
    search_start = q_end - timedelta(days=10)
    search_end   = q_end + timedelta(days=75)
    return search_start.strftime("%Y-%m-%d"), search_end.strftime("%Y-%m-%d")


def _search_edgar(ticker: str, start_dt: str, end_dt: str) -> list[dict]:
    """Query EDGAR full-text search for 8-K filings mentioning earnings call."""
    params = {
        "q": '"earnings call"',
        "dateRange": "custom",
        "startdt": start_dt,
        "enddt": end_dt,
        "entity": ticker,
        "forms": "8-K",
    }
    try:
        resp = requests.get(_EFTS_URL, params=params, headers=_HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        hits = data.get("hits", {}).get("hits", [])
        return hits
    except Exception:
        return []


def _fetch_filing_text(filing_url: str) -> str | None:
    """Download raw text from an EDGAR filing document URL."""
    try:
        resp = requests.get(filing_url, headers=_HEADERS, timeout=30)
        resp.raise_for_status()
        text = resp.text
        # Strip HTML tags if present
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"&nbsp;", " ", text)
        text = re.sub(r"&amp;", "&", text)
        text = re.sub(r"\s{3,}", "\n\n", text)
        return text.strip()
    except Exception:
        return None


def _get_document_links(accession_url: str) -> list[str]:
    """Retrieve document links from an EDGAR filing index page."""
    try:
        resp = requests.get(accession_url, headers=_HEADERS, timeout=15)
        resp.raise_for_status()
        # Find all htm/txt document links
        links = re.findall(r'href="(/Archives/edgar/data/[^"]+\.(?:htm|txt))"', resp.text, re.I)
        return [_EDGAR_BASE + lnk for lnk in links]
    except Exception:
        return []


def fetch_transcript(ticker: str, year: int, quarter: int) -> str | None:
    """
    Attempt to fetch an earnings call transcript for the given ticker/quarter
    from SEC EDGAR 8-K filings using the full-text search API.

    Returns the transcript text as a string, or None if not found.
    """
    ticker = ticker.upper().strip()
    start_dt, end_dt = _quarter_date_range(year, quarter)

    hits = _search_edgar(ticker, start_dt, end_dt)
    if not hits:
        return None

    for hit in hits[:5]:  # Try first 5 results
        source = hit.get("_source", {})
        # Build the filing index URL
        file_date = source.get("file_date", "")
        entity_id = source.get("entity_id", "")
        accession_no = source.get("accession_no", "").replace("-", "")
        if not accession_no:
            continue

        # EDGAR filing index URL pattern
        index_url = (
            f"{_EDGAR_BASE}/cgi-bin/browse-edgar?action=getcompany"
            f"&CIK={entity_id}&type=8-K&dateb=&owner=include&count=40"
        )
        # Try direct accession path
        accession_path = source.get("accession_no", "")
        if accession_path:
            parts = accession_path.split("-")
            if len(parts) == 3:
                cik = parts[0].lstrip("0")
                accession_no_dashed = accession_path
                filing_index = (
                    f"{_EDGAR_BASE}/Archives/edgar/data/{cik}/"
                    f"{accession_no_dashed.replace('-', '')}/{accession_no_dashed}-index.htm"
                )
                doc_links = _get_document_links(filing_index)
                for doc_url in doc_links:
                    text = _fetch_filing_text(doc_url)
                    if text and len(text) > 2000:
                        # Confirm this is an earnings call transcript
                        lower = text.lower()
                        if any(kw in lower for kw in ["operator", "q&a", "question", "earnings call", "conference call"]):
                            return text

        # Fallback: try inline document URL from hit
        inline_url = source.get("file_url", "")
        if inline_url:
            full_url = _EDGAR_BASE + inline_url if inline_url.startswith("/") else inline_url
            text = _fetch_filing_text(full_url)
            if text and len(text) > 2000:
                return text

    return None
