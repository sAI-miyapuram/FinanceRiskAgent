"""Run risk analysis agent workflow via MCP."""

import asyncio
import json
import os
import sys
from datetime import date
from pathlib import Path

import httpx
from rich import print as rprint
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.graph import agent_graph
from agents.state import AgentState

console = Console()
MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:8000")


async def check_mcp_health() -> bool:
    """Check if MCP server is running."""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(f"{MCP_URL}/health")
            r.raise_for_status()
            return True
    except Exception as e:
        console.print(f"[red]❌ MCP server not available at {MCP_URL}[/red]")
        console.print(f"[yellow]Error: {str(e)}[/yellow]")
        console.print(f"[yellow]Start server with: python -m uvicorn mcp_server.app:app --reload[/yellow]")
        return False


async def mcp_call(run_id: str, tool: str, args: dict) -> dict:
    """Call MCP tool via HTTP."""
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            f"{MCP_URL}/call",
            json={"run_id": run_id, "tool": tool, "args": args}
        )
        r.raise_for_status()
        return r.json()


async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Run risk analysis agent for a ticker")
    parser.add_argument("--ticker", required=True, help="Stock ticker symbol")
    parser.add_argument("--mcp-url", default=MCP_URL, help="MCP server URL")
    args = parser.parse_args()
    
    ticker = args.ticker.upper()
    analysis_date = date.today().isoformat()
    run_id = f"run_{ticker}_{analysis_date}"
    
    console.print("\n" + "="*60)
    console.print("🎯 [bold cyan]Finance Risk Review Agent[/bold cyan]")
    console.print("="*60)
    console.print(f"📊 Ticker: [bold]{ticker}[/bold]")
    console.print(f"📅 Date: {analysis_date}")
    console.print(f"🆔 Run ID: {run_id}")
    console.print("="*60 + "\n")
    
    # Check MCP server health
    console.print("🔍 Checking MCP server health...")
    if not await check_mcp_health():
        return 1
    console.print("[green]✅ MCP server is healthy[/green]\n")
    
    # Initialize agent state
    initial_state: AgentState = {
        "ticker": ticker,
        "run_id": run_id,
        "analysis_date": analysis_date,
        "mcp_url": args.mcp_url,
        "filings_found": [],
        "chunks_indexed": 0,
        "risk_queries": [],
        "rag_results": {},
        "risks": [],
        "risk_packet": {},
        "memo_content": "",
        "tool_calls": [],
        "errors": [],
        "status": "initialized"
    }
    
    # Run agent workflow
    console.print("🤖 [bold]Executing agent workflow...[/bold]\n")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        
        # Research phase
        task1 = progress.add_task("🔬 Research: Executing RAG queries...", total=None)
        
        try:
            # Run the agent graph
            final_state = await agent_graph.ainvoke(initial_state)
            
            progress.update(task1, completed=True)
            
            # Check for errors
            if final_state.get("errors"):
                console.print("\n[yellow]⚠️  Warnings/Errors:[/yellow]")
                for error in final_state["errors"]:
                    console.print(f"  - {error}")
                console.print()
            
            # Display results
            risks = final_state.get("risks", [])
            console.print(f"\n✅ [green]Analysis complete![/green]")
            console.print(f"📊 Identified {len(risks)} risks")
            console.print(f"⚠️  {sum(1 for r in risks if r.get('needs_review'))} flagged for review\n")
            
            # Save outputs
            os.makedirs("./outputs", exist_ok=True)
            
            memo_path = f"./outputs/{ticker}_{analysis_date}_memo.md"
            packet_path = f"./outputs/{ticker}_{analysis_date}_risk_packet.json"
            
            # Write memo
            with open(memo_path, "w", encoding="utf-8") as f:
                f.write(final_state["memo_content"])
            
            # Write risk packet
            with open(packet_path, "w", encoding="utf-8") as f:
                json.dump(final_state["risk_packet"], f, indent=2)
            
            console.print("📝 [bold]Output Files:[/bold]")
            console.print(f"  📄 Memo: {memo_path}")
            console.print(f"  📦 Risk Packet: {packet_path}\n")
            
            # Store run summary in MCP memory
            console.print("💾 Storing run summary in MCP memory...")
            await mcp_call(run_id, "memory.put", {
                "namespace": f"runs:{ticker}",
                "key": run_id,
                "value": json.dumps({
                    "memo_path": memo_path,
                    "packet_path": packet_path,
                    "risks_count": len(risks),
                    "needs_review_count": sum(1 for r in risks if r.get("needs_review")),
                    "status": "completed"
                }),
                "ttl_seconds": None,
                "provenance": {"analysis_date": analysis_date}
            })
            console.print("[green]✅ Run summary stored[/green]\n")
            
            # Display sample risk
            if risks:
                console.print("📋 [bold]Sample Risk Item:[/bold]\n")
                sample = risks[0]
                console.print(f"  Risk Type: [cyan]{sample['risk_type']}[/cyan]")
                console.print(f"  Severity: [yellow]{sample['severity']}[/yellow]")
                console.print(f"  Confidence: {sample['confidence']:.1%}")
                console.print(f"  Needs Review: {'⚠️  Yes' if sample.get('needs_review') else '✅ No'}")
                console.print(f"  Evidence Count: {len(sample.get('evidence', []))}")
                if sample.get("evidence"):
                    console.print(f"  Sample Evidence: {sample['evidence'][0]['chunk_id']}\n")
            
            console.print("="*60)
            console.print("✅ [bold green]Risk analysis completed successfully![/bold green]")
            console.print("="*60 + "\n")
            
            return 0
            
        except Exception as e:
            progress.stop()
            console.print(f"\n[red]❌ Error during agent execution:[/red]")
            console.print(f"[red]{str(e)}[/red]\n")
            import traceback
            traceback.print_exc()
            return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
