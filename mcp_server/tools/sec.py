import re
import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict, Any, Optional

USER_AGENT = "TickerRiskAgent/1.0 (contact: demo@example.com)"

def _normalize_ticker(t: str) -> str:
    return t.strip().upper()

async def sec_lookup_cik(ticker: str) -> str:
    # Lightweight ticker->cik mapping using SEC JSON file
    url = "https://www.sec.gov/files/company_tickers.json"
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=30) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()

    t = _normalize_ticker(ticker)
    for _, item in data.items():
        if item.get("ticker", "").upper() == t:
            cik = str(item["cik_str"]).zfill(10)
            return cik
    raise ValueError(f"CIK not found for ticker={ticker}")

async def sec_search_filings(
    ticker: str,
    form_types: List[str],
    start_date: str,
    end_date: str,
    limit: int = 10,
) -> Dict[str, Any]:
    cik = await sec_lookup_cik(ticker)
    sub_url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=30) as client:
        r = await client.get(sub_url)
        r.raise_for_status()
        sub = r.json()

    recent = sub.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accession = recent.get("accessionNumber", [])
    filed = recent.get("filingDate", [])
    primary_doc = recent.get("primaryDocument", [])

    def in_range(d: str) -> bool:
        return start_date <= d <= end_date

    want = set([f.upper() for f in form_types])
    results = []
    for i in range(len(forms)):
        if forms[i].upper() not in want:
            continue
        if not in_range(filed[i]):
            continue
        acc = accession[i].replace("-", "")
        doc_id = f"{cik}:{acc}:{primary_doc[i]}"
        results.append({
            "doc_id": doc_id,
            "cik": cik,
            "accession": accession[i],
            "accession_nodash": acc,
            "form": forms[i],
            "filed_at": filed[i],
            "primary_document": primary_doc[i],
        })
        if len(results) >= limit:
            break

    return {"ticker": _normalize_ticker(ticker), "cik": cik, "results": results}

async def sec_get_filing_html(doc_id: str) -> Dict[str, Any]:
    # doc_id format: cik:accession_nodash:primary_document
    cik, acc_nodash, primary = doc_id.split(":", 2)
    base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_nodash}/{primary}"
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=30) as client:
        r = await client.get(base)
        r.raise_for_status()
        html = r.text
    return {"doc_id": doc_id, "url": base, "html": html}

def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    # remove scripts/styles
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text("\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
