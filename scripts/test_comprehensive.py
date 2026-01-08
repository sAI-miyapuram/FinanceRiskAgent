"""
Comprehensive Test Suite for Finance Risk Review Agent
Tests all components: MCP Server, Ollama, RAG, Agent Workflow, and UI
"""

import sys
import os
import httpx
import asyncio
import time
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

# Test Configuration
MCP_SERVER_URL = "http://127.0.0.1:8000"
OLLAMA_URL = "http://localhost:11434"
TEST_TICKER = "AAPL"
TIMEOUT = 60.0

class TestResult:
    def __init__(self, name: str, passed: bool, message: str = "", duration_ms: int = 0):
        self.name = name
        self.passed = passed
        self.message = message
        self.duration_ms = duration_ms

class TestRunner:
    def __init__(self):
        self.results = []
        self.total_tests = 0
        self.passed_tests = 0
        
    def add_result(self, result: TestResult):
        self.results.append(result)
        self.total_tests += 1
        if result.passed:
            self.passed_tests += 1
            
    def print_summary(self):
        console.print("\n" + "=" * 80)
        console.print("[bold cyan]Test Summary[/bold cyan]")
        console.print("=" * 80)
        
        # Create results table
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Test Name", style="dim", width=50)
        table.add_column("Status", justify="center", width=10)
        table.add_column("Duration (ms)", justify="right", width=12)
        table.add_column("Message", width=30)
        
        for result in self.results:
            status = "[green]✓ PASS[/green]" if result.passed else "[red]✗ FAIL[/red]"
            table.add_row(
                result.name,
                status,
                str(result.duration_ms),
                result.message[:30] if result.message else ""
            )
        
        console.print(table)
        
        # Summary stats
        pass_rate = (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0
        summary_text = f"""
Total Tests: {self.total_tests}
Passed: {self.passed_tests}
Failed: {self.total_tests - self.passed_tests}
Pass Rate: {pass_rate:.1f}%
        """
        
        summary_style = "green" if pass_rate == 100 else "yellow" if pass_rate >= 70 else "red"
        console.print(Panel(summary_text, title="[bold]Results[/bold]", border_style=summary_style))

# Test Functions
async def test_ollama_health(runner: TestRunner):
    """Test 1: Check if Ollama is running"""
    start = time.time()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{OLLAMA_URL}/api/tags")
            duration = int((time.time() - start) * 1000)
            
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                has_llama = any("llama" in name.lower() for name in model_names)
                
                runner.add_result(TestResult(
                    "1. Ollama Server Health",
                    True,
                    f"Found {len(models)} models",
                    duration
                ))
                
                if has_llama:
                    runner.add_result(TestResult(
                        "2. Llama Model Available",
                        True,
                        "Llama model found",
                        duration
                    ))
                else:
                    runner.add_result(TestResult(
                        "2. Llama Model Available",
                        False,
                        "No Llama model found",
                        duration
                    ))
            else:
                runner.add_result(TestResult(
                    "1. Ollama Server Health",
                    False,
                    f"Status: {response.status_code}",
                    duration
                ))
    except Exception as e:
        duration = int((time.time() - start) * 1000)
        runner.add_result(TestResult(
            "1. Ollama Server Health",
            False,
            str(e)[:50],
            duration
        ))

async def test_mcp_server_health(runner: TestRunner):
    """Test 3: Check if MCP Server is running"""
    start = time.time()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{MCP_SERVER_URL}/health")
            duration = int((time.time() - start) * 1000)
            
            if response.status_code == 200:
                data = response.json()
                runner.add_result(TestResult(
                    "3. MCP Server Health",
                    True,
                    f"Version: {data.get('version', 'N/A')}",
                    duration
                ))
            else:
                runner.add_result(TestResult(
                    "3. MCP Server Health",
                    False,
                    f"Status: {response.status_code}",
                    duration
                ))
    except Exception as e:
        duration = int((time.time() - start) * 1000)
        runner.add_result(TestResult(
            "3. MCP Server Health",
            False,
            str(e)[:50],
            duration
        ))

async def test_mcp_tools_list(runner: TestRunner):
    """Test 4: List available MCP tools"""
    start = time.time()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{MCP_SERVER_URL}/tools")
            duration = int((time.time() - start) * 1000)
            
            if response.status_code == 200:
                tools = response.json()
                tool_names = [t.get("name", "") for t in tools]
                
                # Check for essential tools
                essential_tools = ["rag.search", "risk.analyze", "market.get_ticker_info"]
                has_all = all(tool in tool_names for tool in essential_tools)
                
                runner.add_result(TestResult(
                    "4. MCP Tools Registry",
                    has_all,
                    f"Found {len(tools)} tools",
                    duration
                ))
            else:
                runner.add_result(TestResult(
                    "4. MCP Tools Registry",
                    False,
                    f"Status: {response.status_code}",
                    duration
                ))
    except Exception as e:
        duration = int((time.time() - start) * 1000)
        runner.add_result(TestResult(
            "4. MCP Tools Registry",
            False,
            str(e)[:50],
            duration
        ))

async def test_rag_search(runner: TestRunner):
    """Test 5: Test RAG search functionality"""
    start = time.time()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            payload = {
                "name": "rag.search",
                "arguments": {
                    "ticker": TEST_TICKER,
                    "category": "legal",
                    "top_k": 5
                }
            }
            response = await client.post(f"{MCP_SERVER_URL}/tools/call", json=payload)
            duration = int((time.time() - start) * 1000)
            
            if response.status_code == 200:
                data = response.json()
                content = data.get("content", [])
                
                if isinstance(content, list) and len(content) > 0:
                    runner.add_result(TestResult(
                        "5. RAG Search Tool",
                        True,
                        f"Retrieved {len(content)} chunks",
                        duration
                    ))
                else:
                    runner.add_result(TestResult(
                        "5. RAG Search Tool",
                        False,
                        "No results returned",
                        duration
                    ))
            else:
                runner.add_result(TestResult(
                    "5. RAG Search Tool",
                    False,
                    f"Status: {response.status_code}",
                    duration
                ))
    except Exception as e:
        duration = int((time.time() - start) * 1000)
        runner.add_result(TestResult(
            "5. RAG Search Tool",
            False,
            str(e)[:50],
            duration
        ))

async def test_market_data(runner: TestRunner):
    """Test 6: Test market data retrieval"""
    start = time.time()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            payload = {
                "name": "market.get_ticker_info",
                "arguments": {
                    "ticker": TEST_TICKER
                }
            }
            response = await client.post(f"{MCP_SERVER_URL}/tools/call", json=payload)
            duration = int((time.time() - start) * 1000)
            
            if response.status_code == 200:
                data = response.json()
                content = data.get("content", [])
                
                if content and len(content) > 0:
                    runner.add_result(TestResult(
                        "6. Market Data Tool",
                        True,
                        "Market data retrieved",
                        duration
                    ))
                else:
                    runner.add_result(TestResult(
                        "6. Market Data Tool",
                        False,
                        "No market data",
                        duration
                    ))
            else:
                runner.add_result(TestResult(
                    "6. Market Data Tool",
                    False,
                    f"Status: {response.status_code}",
                    duration
                ))
    except Exception as e:
        duration = int((time.time() - start) * 1000)
        runner.add_result(TestResult(
            "6. Market Data Tool",
            False,
            str(e)[:50],
            duration
        ))

async def test_chat_api(runner: TestRunner):
    """Test 7: Test chat API endpoint"""
    start = time.time()
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            payload = {
                "ticker": TEST_TICKER,
                "query": "What are the main risks?",
                "history": []
            }
            response = await client.post(f"{MCP_SERVER_URL}/api/chat", json=payload)
            duration = int((time.time() - start) * 1000)
            
            if response.status_code == 200:
                data = response.json()
                has_answer = "answer" in data and len(data["answer"]) > 0
                
                runner.add_result(TestResult(
                    "7. Chat API Endpoint",
                    has_answer,
                    f"Response: {len(data.get('answer', ''))} chars",
                    duration
                ))
            else:
                runner.add_result(TestResult(
                    "7. Chat API Endpoint",
                    False,
                    f"Status: {response.status_code}",
                    duration
                ))
    except Exception as e:
        duration = int((time.time() - start) * 1000)
        runner.add_result(TestResult(
            "7. Chat API Endpoint",
            False,
            str(e)[:50],
            duration
        ))

async def test_database_exists(runner: TestRunner):
    """Test 8: Check if database exists"""
    start = time.time()
    db_path = Path("mcp.db")
    
    if db_path.exists():
        size_mb = db_path.stat().st_size / (1024 * 1024)
        runner.add_result(TestResult(
            "8. Database File",
            True,
            f"Size: {size_mb:.2f} MB",
            int((time.time() - start) * 1000)
        ))
    else:
        runner.add_result(TestResult(
            "8. Database File",
            False,
            "mcp.db not found",
            int((time.time() - start) * 1000)
        ))

async def test_chroma_index(runner: TestRunner):
    """Test 9: Check if ChromaDB index exists"""
    start = time.time()
    chroma_path = Path("data/indices/chroma")
    
    if chroma_path.exists() and chroma_path.is_dir():
        runner.add_result(TestResult(
            "9. ChromaDB Index",
            True,
            "Vector store found",
            int((time.time() - start) * 1000)
        ))
    else:
        runner.add_result(TestResult(
            "9. ChromaDB Index",
            False,
            "Vector store not found",
            int((time.time() - start) * 1000)
        ))

async def main():
    console.print(Panel.fit(
        "[bold cyan]Finance Risk Review Agent - Comprehensive Test Suite[/bold cyan]\n"
        f"Testing against: {MCP_SERVER_URL}\n"
        f"Test Ticker: {TEST_TICKER}",
        border_style="cyan"
    ))
    
    runner = TestRunner()
    
    console.print("\n[bold yellow]Running tests...[/bold yellow]\n")
    
    # Run all tests
    await test_ollama_health(runner)
    await test_mcp_server_health(runner)
    await test_mcp_tools_list(runner)
    await test_rag_search(runner)
    await test_market_data(runner)
    await test_chat_api(runner)
    await test_database_exists(runner)
    await test_chroma_index(runner)
    
    # Print summary
    runner.print_summary()
    
    # Exit code
    sys.exit(0 if runner.passed_tests == runner.total_tests else 1)

if __name__ == "__main__":
    asyncio.run(main())
