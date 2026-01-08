import asyncio
import json
import os
import hashlib
from datetime import date
from typing import List, Dict, Any

import httpx
from rich import print

MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:8000")

def chunk_text(text: str, chunk_size: int = 2000, overlap: int = 200) -> List[str]:
    # MVP character-based chunking (stable + simple)
    chunks = []
    i = 0
    n = len(text)
    while i < n:
        j = min(n, i + chunk_size)
        chunks.append(text[i:j])
        i = max(i + chunk_size - overlap, i + 1)
    return chunks

def make_chunk_id(doc_id: str, idx: int, content: str) -> str:
    h = hashlib.sha1((doc_id + f":{idx}:" + content[:200]).encode("utf-8")).hexdigest()[:16]
    return f"chunk_{h}_{idx}"

async def mcp_call(run_id: str, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(f"{MCP_URL}/call", json={"run_id": run_id, "tool": tool, "args": args})
        r.raise_for_status()
        return r.json()

async def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--ticker", required=True)
    p.add_argument("--forms", default="10-K,10-Q")
    p.add_argument("--start", default="2022-01-01")
    p.add_argument("--end", default=str(date.today()))
    p.add_argument("--limit", type=int, default=3)
    args = p.parse_args()

    run_id = f"ingest_{args.ticker}_{date.today().isoformat()}"

    forms = [f.strip() for f in args.forms.split(",") if f.strip()]
    resp = await mcp_call(run_id, "sec.search_filings", {
        "ticker": args.ticker,
        "form_types": forms,
        "start_date": args.start,
        "end_date": args.end,
        "limit": args.limit
    })

    if not resp["ok"]:
        raise RuntimeError(resp["error"])

    filings = resp["result"]["results"]
    print(f"[green]Found {len(filings)} filings[/green]")

    os.makedirs("./data/raw", exist_ok=True)
    os.makedirs("./data/parsed", exist_ok=True)

    all_chunks = []

    for f in filings:
        doc_id = f["doc_id"]
        filed_at = f["filed_at"]
        form = f["form"]

        html_resp = await mcp_call(run_id, "sec.get_filing_html", {"doc_id": doc_id})
        if not html_resp["ok"]:
            print(f"[red]Failed fetch {doc_id}: {html_resp['error']}[/red]")
            continue

        html = html_resp["result"]["html"]
        url = html_resp["result"]["url"]

        raw_path = f"./data/raw/{doc_id.replace(':','_')}.html"
        with open(raw_path, "w", encoding="utf-8") as fp:
            fp.write(html)

        # Convert HTML->text locally (same logic as server would; MVP OK)
        from bs4 import BeautifulSoup
        import re
        soup = BeautifulSoup(html, "lxml")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text("\n")
        text = re.sub(r"\n{3,}", "\n\n", text).strip()

        parsed_path = f"./data/parsed/{doc_id.replace(':','_')}.json"
        with open(parsed_path, "w", encoding="utf-8") as fp:
            json.dump({"doc_id": doc_id, "url": url, "text": text, "meta": f}, fp)

        parts = chunk_text(text)
        for idx, part in enumerate(parts):
            chunk_id = make_chunk_id(doc_id, idx, part)
            all_chunks.append({
                "chunk_id": chunk_id,
                "text": part,
                "metadata": {
                    "ticker": args.ticker.upper(),
                    "doc_id": doc_id,
                    "form": form,
                    "filed_at": filed_at,
                    "chunk_index": idx
                }
            })

        print(f"[cyan]{form} {filed_at}[/cyan] chunks={len(parts)}")

    up = await mcp_call(run_id, "rag.upsert_chunks", {"chunks": all_chunks})
    if not up["ok"]:
        raise RuntimeError(up["error"])

    print(f"[green]Upserted {up['result']['upserted']} chunks[/green]")

if __name__ == "__main__":
    asyncio.run(main())
