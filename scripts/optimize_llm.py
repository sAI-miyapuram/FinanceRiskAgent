"""
LLM Performance Optimization Script

This script tests different model configurations and provides recommendations
for optimal performance while maintaining decision quality.
"""

import asyncio
import time
import json
import sys
import os
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime
import traceback

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from mcp_server.llm.providers import get_provider
from mcp_server.llm.model_config import MODEL_CONFIGS
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


class LLMBenchmark:
    """Benchmark different LLM configurations."""
    
    def __init__(self):
        self.results = []
        
    async def test_model(
        self, 
        model_name: str, 
        test_prompts: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Test a single model with multiple prompts."""
        console.print(f"\n[cyan]Testing model: {model_name}[/cyan]")
        
        if model_name not in MODEL_CONFIGS:
            console.print(f"[red]Model {model_name} not found in configs[/red]")
            return None
            
        try:
            provider = get_provider(model_name)
        except Exception as e:
            console.print(f"[red]Failed to load provider: {str(e)}[/red]")
            return None
        
        latencies = []
        successes = 0
        failures = 0
        quality_scores = []
        
        for idx, test in enumerate(test_prompts, 1):
            try:
                start = time.time()
                response = await provider.generate(
                    test["prompt"],
                    test.get("system_prompt", "")
                )
                latency_ms = (time.time() - start) * 1000
                latencies.append(latency_ms)
                
                # Basic quality check - did we get valid JSON?
                quality = self._check_response_quality(
                    response.content, 
                    test.get("expected_type", "json")
                )
                quality_scores.append(quality)
                
                successes += 1
                console.print(f"  [green]✓[/green] Test {idx}: {latency_ms:.0f}ms (quality: {quality:.1%})")
                
            except Exception as e:
                failures += 1
                console.print(f"  [red]✗[/red] Test {idx}: {str(e)}")
        
        if not latencies:
            return None
            
        return {
            "model_name": model_name,
            "provider": MODEL_CONFIGS[model_name].provider,
            "config": {
                "context_window": MODEL_CONFIGS[model_name].context_window,
                "timeout": MODEL_CONFIGS[model_name].timeout,
                "temperature": MODEL_CONFIGS[model_name].temperature
            },
            "performance": {
                "avg_latency_ms": sum(latencies) / len(latencies),
                "min_latency_ms": min(latencies),
                "max_latency_ms": max(latencies),
                "p95_latency_ms": sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) > 1 else latencies[0]
            },
            "reliability": {
                "success_rate": successes / (successes + failures),
                "total_tests": len(test_prompts),
                "successes": successes,
                "failures": failures
            },
            "quality": {
                "avg_quality_score": sum(quality_scores) / len(quality_scores) if quality_scores else 0,
                "quality_scores": quality_scores
            }
        }
    
    def _check_response_quality(self, content: str, expected_type: str) -> float:
        """Check response quality based on expected format."""
        score = 0.0
        
        # Basic formatting check
        if content and len(content) > 10:
            score += 0.3
        
        # JSON validation for structured outputs
        if expected_type == "json":
            try:
                # Try to extract and parse JSON
                if "{" in content and "}" in content:
                    json_str = content[content.find("{"):content.rfind("}")+1]
                    parsed = json.loads(json_str)
                    score += 0.5
                    
                    # Check for required fields
                    if "severity" in parsed:
                        score += 0.1
                    if "summary" in parsed:
                        score += 0.1
            except:
                pass
        else:
            # For text responses, check length and coherence
            if len(content) > 50:
                score += 0.7
        
        return min(score, 1.0)
    
    async def run_benchmarks(self) -> List[Dict[str, Any]]:
        """Run benchmarks on all available models."""
        console.print("\n[bold cyan]═══ LLM Performance Benchmark ═══[/bold cyan]\n")
        
        # Define test prompts covering different use cases
        test_prompts = [
            {
                "prompt": "Analyze this evidence for liquidity risk: 'Cash decreased 40% YoY. Working capital ratio fell to 0.8.'",
                "system_prompt": "You are a financial risk analyst.",
                "expected_type": "json"
            },
            {
                "prompt": "Assess legal risk based on: 'Company facing class-action lawsuit. Potential damages $500M.'",
                "system_prompt": "You are a financial risk analyst.",
                "expected_type": "json"
            },
            {
                "prompt": "Rate operational risk: 'Supply chain disrupted. Single supplier dependency 80%.'",
                "system_prompt": "You are a financial risk analyst.",
                "expected_type": "json"
            }
        ]
        
        # Test available models
        models_to_test = []
        
        # Always test the fast model
        if "llama3.2-1b" in MODEL_CONFIGS:
            models_to_test.append("llama3.2-1b")
        
        # Test fine-tuned if available
        if "risk-analyst" in MODEL_CONFIGS:
            models_to_test.append("risk-analyst")
        
        # Test standard llama3 for comparison
        if "llama3" in MODEL_CONFIGS:
            models_to_test.append("llama3")
        
        results = []
        for model_name in models_to_test:
            result = await self.test_model(model_name, test_prompts)
            if result:
                results.append(result)
                self.results.append(result)
        
        return results
    
    def generate_report(self, results: List[Dict[str, Any]]):
        """Generate a formatted benchmark report."""
        console.print("\n[bold cyan]═══ Benchmark Results ═══[/bold cyan]\n")
        
        # Performance comparison table
        perf_table = Table(title="Performance Metrics")
        perf_table.add_column("Model", style="cyan")
        perf_table.add_column("Provider", style="magenta")
        perf_table.add_column("Avg Latency", justify="right")
        perf_table.add_column("P95 Latency", justify="right")
        perf_table.add_column("Success Rate", justify="right")
        perf_table.add_column("Quality", justify="right")
        
        for r in sorted(results, key=lambda x: x["performance"]["avg_latency_ms"]):
            perf_table.add_row(
                r["model_name"],
                r["provider"],
                f"{r['performance']['avg_latency_ms']:.0f}ms",
                f"{r['performance']['p95_latency_ms']:.0f}ms",
                f"{r['reliability']['success_rate']:.0%}",
                f"{r['quality']['avg_quality_score']:.0%}"
            )
        
        console.print(perf_table)
        
        # Recommendations
        console.print("\n[bold cyan]═══ Recommendations ═══[/bold cyan]\n")
        
        # Find fastest reliable model
        reliable_models = [r for r in results if r["reliability"]["success_rate"] >= 0.8]
        if reliable_models:
            fastest = min(reliable_models, key=lambda x: x["performance"]["avg_latency_ms"])
            console.print(f"[green]✓ Fastest Reliable Model:[/green] {fastest['model_name']}")
            console.print(f"  Average Latency: {fastest['performance']['avg_latency_ms']:.0f}ms")
            console.print(f"  Success Rate: {fastest['reliability']['success_rate']:.0%}")
            console.print(f"  Quality Score: {fastest['quality']['avg_quality_score']:.0%}")
            
        # Find highest quality model
        if results:
            best_quality = max(results, key=lambda x: x["quality"]["avg_quality_score"])
            if best_quality["quality"]["avg_quality_score"] > 0.7:
                console.print(f"\n[green]✓ Highest Quality Model:[/green] {best_quality['model_name']}")
                console.print(f"  Quality Score: {best_quality['quality']['avg_quality_score']:.0%}")
                console.print(f"  Average Latency: {best_quality['performance']['avg_latency_ms']:.0f}ms")
        
        # Chat API optimization
        console.print("\n[yellow]Chat API Optimization:[/yellow]")
        if reliable_models:
            fast_enough = [r for r in reliable_models if r["performance"]["avg_latency_ms"] < 15000]
            if fast_enough:
                console.print(f"  • Use {fast_enough[0]['model_name']} for chat (target <30s response)")
            else:
                console.print(f"  • All models may exceed 30s chat timeout")
                console.print(f"  • Consider increasing timeout or using streaming")
        
        # Save report
        report_path = Path("outputs") / f"llm_benchmark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "results": results,
                "summary": {
                    "models_tested": len(results),
                    "fastest_model": fastest["model_name"] if reliable_models else None,
                    "best_quality": best_quality["model_name"] if results else None
                }
            }, f, indent=2)
        
        console.print(f"\n[dim]Report saved to: {report_path}[/dim]")


async def main():
    """Run the optimization benchmark."""
    benchmark = LLMBenchmark()
    
    try:
        results = await benchmark.run_benchmarks()
        
        if not results:
            console.print("[red]No models could be tested. Check your Ollama installation.[/red]")
            return 1
        
        benchmark.generate_report(results)
        
        console.print("\n[green]✓ Benchmark completed successfully![/green]")
        return 0
        
    except Exception as e:
        console.print(f"\n[red]Benchmark failed: {str(e)}[/red]")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
