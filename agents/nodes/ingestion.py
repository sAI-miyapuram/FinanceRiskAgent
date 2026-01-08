"""Ingestion node - ensures SEC filings are available before analysis."""

import asyncio
import httpx
import hashlib
import re
from datetime import date, timedelta
from typing import Dict, Any, List
from bs4 import BeautifulSoup
from ..state import AgentState


def chunk_text(text: str, chunk_size: int = 2000, overlap: int = 200) -> List[str]:
    """MVP character-based chunking (stable + simple)"""
    chunks = []
    i = 0
    n = len(text)
    while i < n:
        j = min(n, i + chunk_size)
        chunks.append(text[i:j])
        i = max(i + chunk_size - overlap, i + 1)
    return chunks


def make_chunk_id(doc_id: str, idx: int, content: str) -> str:
    """Generate unique chunk ID"""
    h = hashlib.sha1((doc_id + f":{idx}:" + content[:200]).encode("utf-8")).hexdigest()[:16]
    return f"chunk_{h}_{idx}"


async def mcp_call(client: httpx.AsyncClient, mcp_url: str, run_id: str, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """Call MCP tool via HTTP client."""
    r = await client.post(
        f"{mcp_url}/call",
        json={"run_id": run_id, "tool": tool, "args": args}
    )
    r.raise_for_status()
    return r.json()


async def check_filings_exist(client: httpx.AsyncClient, mcp_url: str, run_id: str, ticker: str) -> bool:
    """Check if any filings exist for the ticker in the database."""
    try:
        # Try a simple RAG search to see if we have any data
        resp = await mcp_call(
            client, mcp_url, run_id, "rag.search",
            {"query": "risk", "ticker": ticker, "top_k": 1, "search_mode": "hybrid"}
        )
        
        if resp.get("ok") and resp.get("result", {}).get("items"):
            return True
        return False
    except Exception:
        return False


async def ingest_sec_filings(client: httpx.AsyncClient, mcp_url: str, run_id: str, ticker: str) -> Dict[str, Any]:
    """
    Ingest SEC filings for the given ticker.
    Fetches recent 10-K and 10-Q filings and indexes them.
    """
    errors = []
    filings_found = []
    chunks_indexed = 0
    
    try:
        # Search for recent filings (last 2 years)
        end_date = date.today()
        start_date = end_date - timedelta(days=730)  # 2 years
        
        forms = ["10-K", "10-Q"]
        
        search_resp = await mcp_call(client, mcp_url, run_id, "sec.search_filings", {
            "ticker": ticker,
            "form_types": forms,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "limit": 3  # Get 3 most recent filings
        })
        
        if not search_resp.get("ok"):
            errors.append(f"Filing search failed: {search_resp.get('error')}")
            return {
                "filings_found": [],
                "chunks_indexed": 0,
                "errors": errors,
                "ingestion_status": "failed"
            }
        
        filings = search_resp.get("result", {}).get("results", [])
        
        if not filings:
            errors.append(f"No SEC filings found for {ticker}")
            return {
                "filings_found": [],
                "chunks_indexed": 0,
                "errors": errors,
                "ingestion_status": "no_filings"
            }
        
        all_chunks = []
        
        # Process each filing
        for filing in filings:
            doc_id = filing["doc_id"]
            filed_at = filing["filed_at"]
            form = filing["form"]
            
            try:
                # Fetch HTML content
                html_resp = await mcp_call(client, mcp_url, run_id, "sec.get_filing_html", {
                    "doc_id": doc_id
                })
                
                if not html_resp.get("ok"):
                    errors.append(f"Failed to fetch {doc_id}: {html_resp.get('error')}")
                    continue
                
                html = html_resp["result"]["html"]
                url = html_resp["result"]["url"]
                
                # Convert HTML to text
                soup = BeautifulSoup(html, "lxml")
                for tag in soup(["script", "style", "noscript"]):
                    tag.decompose()
                text = soup.get_text("\n")
                text = re.sub(r"\n{3,}", "\n\n", text).strip()
                
                # Chunk the text
                parts = chunk_text(text)
                
                for idx, part in enumerate(parts):
                    chunk_id = make_chunk_id(doc_id, idx, part)
                    all_chunks.append({
                        "chunk_id": chunk_id,
                        "text": part,
                        "metadata": {
                            "ticker": ticker.upper(),
                            "doc_id": doc_id,
                            "form": form,
                            "filed_at": filed_at,
                            "chunk_index": idx
                        }
                    })
                
                filings_found.append({
                    "doc_id": doc_id,
                    "form": form,
                    "filed_at": filed_at,
                    "chunks": len(parts)
                })
                
            except Exception as e:
                errors.append(f"Error processing {doc_id}: {str(e)}")
                continue
        
        # Upsert all chunks to the database
        if all_chunks:
            try:
                upsert_resp = await mcp_call(client, mcp_url, run_id, "rag.upsert_chunks", {
                    "chunks": all_chunks
                })
                
                if upsert_resp.get("ok"):
                    chunks_indexed = upsert_resp["result"]["upserted"]
                else:
                    errors.append(f"Chunk upsert failed: {upsert_resp.get('error')}")
            except Exception as e:
                errors.append(f"Upsert exception: {str(e)}")
        
        return {
            "filings_found": filings_found,
            "chunks_indexed": chunks_indexed,
            "errors": errors,
            "ingestion_status": "success" if chunks_indexed > 0 else "failed"
        }
        
    except Exception as e:
        errors.append(f"Ingestion exception: {str(e)}")
        return {
            "filings_found": [],
            "chunks_indexed": 0,
            "errors": errors,
            "ingestion_status": "failed"
        }


async def ingestion_node(state: AgentState) -> Dict[str, Any]:
    """
    Check if SEC filings exist for the ticker.
    If not, automatically ingest them before proceeding with analysis.
    """
    ticker = state["ticker"]
    run_id = state["run_id"]
    mcp_url = state["mcp_url"]
    
    errors = []
    filings_found = []
    chunks_indexed = 0
    ingestion_performed = False
    
    async with httpx.AsyncClient(timeout=600) as client:
        # Check if filings already exist
        filings_exist = await check_filings_exist(client, mcp_url, run_id, ticker)
        
        if filings_exist:
            # Filings already available, no need to ingest
            return {
                "filings_found": state.get("filings_found", []),
                "chunks_indexed": state.get("chunks_indexed", 0),
                "errors": state.get("errors", []),
                "status": "ingestion_skipped",
                "ingestion_performed": False
            }
        
        # Filings don't exist, perform ingestion
        ingestion_performed = True
        result = await ingest_sec_filings(client, mcp_url, run_id, ticker)
        
        filings_found = result["filings_found"]
        chunks_indexed = result["chunks_indexed"]
        errors.extend(result["errors"])
    
    return {
        "filings_found": filings_found,
        "chunks_indexed": chunks_indexed,
        "errors": errors,
        "status": "ingestion_complete" if chunks_indexed > 0 else "ingestion_failed",
        "ingestion_performed": ingestion_performed
    }
