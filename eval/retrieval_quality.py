"""Retrieval Quality evaluation for the RAG engine."""

import asyncio
import json
from typing import List, Dict, Any
from rich.console import Console
from rich.table import Table
import httpx
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

console = Console()
MCP_URL = "http://127.0.0.1:8000"

# Gold Standard: (Query -> Expected Relevant Keywords in top results)
GOLD_SAMPLES = [
    {
        "ticker": "AAPL",
        "query": "antitrust litigation and DOJ lawsuits",
        "keywords": ["Department of Justice", "court", "complaint", "monopolization"]
    },
    {
        "ticker": "AAPL",
        "query": "cash reserves and share buybacks",
        "keywords": ["billion", "marketable securities", "repurchase", "dividend"]
    }
]

async def test_retrieval():
    console.print(f"\n[bold cyan]🔍 Testing RAG Retrieval Precision...[/bold cyan]\n")
    
    table = Table(title="RAG Retrieval Quality")
    table.add_column("Query", style="yellow")
    table.add_column("Precision@5", justify="right")
    table.add_column("Recall (Keywords)", style="green")
    table.add_column("Snippet Preview", style="dim")
    
    async with httpx.AsyncClient(timeout=30) as client:
        for sample in GOLD_SAMPLES:
            payload = {
                "run_id": "eval_retrieval",
                "tool": "rag.search",
                "args": {
                    "ticker": sample["ticker"],
                    "query": sample["query"],
                    "top_k": 5
                }
            }
            
            try:
                resp = await client.post(f"{MCP_URL}/call", json=payload)
                data = resp.json()
                
                if not data.get("ok"):
                    console.print(f"[red]Error for '{sample['query']}': {data.get('error')}[/red]")
                    continue
                    
                items = data["result"].get("items", [])
                
                # Check keyword recall
                found_keywords = []
                all_text = " ".join([item["text"].lower() for item in items])
                for kw in sample["keywords"]:
                    if kw.lower() in all_text:
                        found_keywords.append(kw)
                
                recall_pct = (len(found_keywords) / len(sample["keywords"])) * 100 if sample["keywords"] else 0
                
                preview = items[0]["text"][:100].replace("\n", " ") + "..." if items else "N/A"
                
                table.add_row(
                    sample["query"],
                    f"{len(items)}/5",
                    f"{recall_pct:.0f}% ({len(found_keywords)}/{len(sample['keywords'])})",
                    preview
                )
                
            except Exception as e:
                console.print(f"[red]Exception: {e}[/red]")
                
    console.print(table)

if __name__ == "__main__":
    asyncio.run(test_retrieval())
