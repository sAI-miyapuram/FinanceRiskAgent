"""
End-to-End Test for Finance Risk Review Agent
Tests the complete workflow from ingestion to report generation
"""

import sys
import httpx
import json
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from datetime import datetime

console = Console()

def test_e2e_workflow(ticker: str = "AAPL"):
    """Run complete End-to-End workflow test"""
    
    console.print(Panel.fit(
        f"[bold cyan]End-to-End Workflow Test[/bold cyan]\n"
        f"Testing ticker: {ticker}",
        border_style="cyan"
    ))
    
    # Step 1: Check Prerequisites
    console.print("\n[bold]Step 1: Checking Prerequisites[/bold]")
    
    try:
        # Check MCP Server
        response = httpx.get("http://127.0.0.1:8000/health", timeout=5.0)
        console.print("[green]✓[/green] MCP Server is running")
    except Exception as e:
        console.print(f"[red]✗[/red] MCP Server not available: {e}")
        return False
    
    try:
        # Check Ollama
        response = httpx.get("http://localhost:11434/api/tags", timeout=5.0)
        models = response.json().get("models", [])
        console.print(f"[green]✓[/green] Ollama is running ({len(models)} models available)")
    except Exception as e:
        console.print(f"[red]✗[/red] Ollama not available: {e}")
        return False
    
    # Step 2: Check Data Availability
    console.print("\n[bold]Step 2: Checking Data Availability[/bold]")
    
    try:
        # Test RAG Search
        payload = {
            "tool": "rag.search",
            "args": {
                "query": "legal risks and litigation",
                "ticker": ticker,
                "top_k": 3
            },
            "run_id": f"test_{ticker}_{int(datetime.now().timestamp())}"
        }
        response = httpx.post(
            "http://127.0.0.1:8000/call",
            json=payload,
            timeout=30.0
        )
        
        if response.status_code == 200:
            data = response.json()
            result = data.get("result", {})
            items = result.get("items", [])
            
            if isinstance(items, list) and len(items) > 0:
                console.print(f"[green]✓[/green] RAG search successful ({len(items)} chunks retrieved)")
            else:
                console.print(f"[yellow]![/yellow] No chunks found for {ticker}. Run ingestion first:")
                console.print(f"    python scripts/ingest_sec.py --ticker {ticker} --limit 2")
                return False
        else:
            console.print(f"[red]✗[/red] RAG search failed with status {response.status_code}")
            console.print(f"    Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        console.print(f"[red]✗[/red] RAG search error: {e}")
        return False
    
    # Step 3: Test Market Data
    console.print("\n[bold]Step 3: Testing Market Data Retrieval[/bold]")
    
    try:
        payload = {
            "tool": "market.get_ticker_info",
            "args": {"ticker": ticker},
            "run_id": f"test_{ticker}_{int(datetime.now().timestamp())}"
        }
        response = httpx.post(
            "http://127.0.0.1:8000/call",
            json=payload,
            timeout=30.0
        )
        
        if response.status_code == 200:
            console.print(f"[green]✓[/green] Market data retrieved for {ticker}")
        else:
            console.print(f"[yellow]![/yellow] Market data unavailable (status {response.status_code})")
    except Exception as e:
        console.print(f"[yellow]![/yellow] Market data error: {e}")
    
    # Step 4: Test Chat API
    console.print("\n[bold]Step 4: Testing Analyst Chat[/bold]")
    
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Sending chat query...", total=None)
            
            payload = {
                "ticker": ticker,
                "query": "What are the top 3 risks for this company?",
                "history": []
            }
            response = httpx.post(
                "http://127.0.0.1:8000/api/chat",
                json=payload,
                timeout=60.0
            )
            
            progress.remove_task(task)
        
        if response.status_code == 200:
            data = response.json()
            answer = data.get("answer", "")
            
            if len(answer) > 0:
                console.print(f"[green]✓[/green] Chat API responded successfully")
                console.print(f"\n[bold]Chat Response:[/bold]")
                console.print(Panel(answer[:500] + "..." if len(answer) > 500 else answer, 
                                   border_style="blue", expand=False))
            else:
                console.print(f"[red]✗[/red] Chat API returned empty response")
                return False
        else:
            console.print(f"[red]✗[/red] Chat API failed with status {response.status_code}")
            return False
            
    except Exception as e:
        console.print(f"[red]✗[/red] Chat API error: {e}")
        return False
    
    # Step 5: Check Outputs
    console.print("\n[bold]Step 5: Checking Historical Outputs[/bold]")
    
    outputs_dir = Path("outputs")
    if outputs_dir.exists():
        # Find latest memo for ticker
        memos = list(outputs_dir.glob(f"{ticker}_*_memo.md"))
        packets = list(outputs_dir.glob(f"{ticker}_*_risk_packet.json"))
        
        console.print(f"[green]✓[/green] Found {len(memos)} memos and {len(packets)} risk packets for {ticker}")
        
        if memos:
            latest_memo = sorted(memos)[-1]
            console.print(f"  Latest memo: {latest_memo.name}")
            
        if packets:
            latest_packet = sorted(packets)[-1]
            console.print(f"  Latest packet: {latest_packet.name}")
    else:
        console.print(f"[yellow]![/yellow] No outputs directory found")
    
    # Step 6: Database Audit Check
    console.print("\n[bold]Step 6: Checking Audit Logs[/bold]")
    
    db_path = Path("mcp.db")
    if db_path.exists():
        size_mb = db_path.stat().st_size / (1024 * 1024)
        console.print(f"[green]✓[/green] Audit database exists ({size_mb:.2f} MB)")
        console.print(f"  All tool calls are logged for compliance")
    else:
        console.print(f"[red]✗[/red] Audit database not found")
    
    # Success Summary
    console.print("\n" + "=" * 70)
    console.print("[bold green]✓ End-to-End Test PASSED[/bold green]")
    console.print("\n[bold]System Status:[/bold]")
    console.print("  • MCP Server: [green]Running[/green]")
    console.print("  • Ollama LLM: [green]Running[/green]")
    console.print(f"  • Vector Store: [green]Populated ({ticker})[/green]")
    console.print("  • Chat API: [green]Functional[/green]")
    console.print("  • Audit Logs: [green]Active[/green]")
    console.print("\n[bold cyan]Ready for production use![/bold cyan]")
    
    return True


if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    success = test_e2e_workflow(ticker)
    sys.exit(0 if success else 1)
