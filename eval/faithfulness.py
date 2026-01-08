"""Faithfulness and Citation validation for Finance Risk Review Agent."""

import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Any

import httpx
from rich.console import Console
from rich.table import Table

console = Console()
MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:8000")


async def mcp_call(tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            f"{MCP_URL}/call",
            json={"run_id": "eval_faithfulness", "tool": tool, "args": args}
        )
        r.raise_for_status()
        return r.json()


async def check_citations(ticker: str, packet_path: str):
    """
    Validate that all chunk_ids in the risk packet exist in the RAG store
    and the content is relevant to the risk summary.
    """
    if not os.path.exists(packet_path):
        console.print(f"[red]❌ Risk packet not found at {packet_path}[/red]")
        return
    
    with open(packet_path, "r", encoding="utf-8") as f:
        packet = json.load(f)
    
    risks = packet.get("risks", [])
    
    table = Table(title=f"Citation Faithfulness Check: {ticker}")
    table.add_column("Risk Type")
    table.add_column("Chunk ID")
    table.add_column("Status")
    table.add_column("Score")
    
    all_valid = True
    
    for risk in risks:
        risk_type = risk["risk_type"]
        evidence = risk.get("evidence", [])
        
        for ev in evidence:
            chunk_id = ev["chunk_id"]
            
            # Verify chunk exists and is relevant via RAG search on the chunk_id (using a query that should match)
            # Or better, we should have a 'rag.get_chunk' tool. Since we don't, we'll search for the chunk text.
            resp = await mcp_call("rag.search", {
                "query": ev["excerpt"][:200],
                "ticker": ticker,
                "top_k": 1
            })
            
            if resp["ok"] and resp["result"]["items"]:
                match = resp["result"]["items"][0]
                if match["chunk_id"] == chunk_id:
                    status = "[green]✅ Found[/green]"
                    score = f"{match['distance']:.4f}"
                else:
                    status = "[yellow]⚠️ Partial[/yellow]"
                    score = "Mismatched ID"
                    all_valid = False
            else:
                status = "[red]❌ Missing[/red]"
                score = "N/A"
                all_valid = False
                
            table.add_row(risk_type, chunk_id, status, score)
            
    console.print(table)
    return all_valid


async def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", required=True)
    parser.add_argument("--date", default="2025-12-29")
    args = parser.parse_args()
    
    packet_path = f"./outputs/{args.ticker}_{args.date}_risk_packet.json"
    
    console.print(f"\n[bold cyan]Evaluating Faithfulness for {args.ticker}...[/bold cyan]\n")
    
    success = await check_citations(args.ticker, packet_path)
    
    if success:
        console.print("\n[green]✅ All citations verified in RAG store.[/green]\n")
    else:
        console.print("\n[red]❌ Some citations could not be verified.[/red]\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
