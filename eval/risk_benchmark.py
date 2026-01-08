"""Evaluation script to baseline LLM performance on Risk Analysis."""

import json
import asyncio
from pathlib import Path
from rich.console import Console
from rich.table import Table
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from mcp_server.llm.providers import get_provider
from mcp_server.llm.model_config import DEFAULT_MODEL

console = Console()

# Sample test cases (Evidence -> Expected Topic)
EVAL_CASES = [
    {
        "topic": "Legal",
        "evidence": "In March 2024, the Commission announced that it had opened a formal noncompliance investigation against the Company under Article 5(4) of the EU DMA. On April 23, 2025, the Commission fined the Company €500 million."
    },
    {
        "topic": "Liquidity",
        "evidence": "As of September 27, 2025, the Company's cash, cash equivalents and marketable securities were $156.7 billion. The Company utilized the final $19.8 billion under the May 2024 share repurchase program."
    }
]

async def evaluate_model(model_name: str):
    provider = get_provider(model_name)
    results = []
    
    console.print(f"\n[bold blue]📊 Evaluating Model: {model_name}[/bold blue]\n")
    
    for case in EVAL_CASES:
        prompt = f"Analyze the financial risks in the provided SEC evidence for {case['topic']}:\n\n{case['evidence']}"
        system_prompt = "You are a Senior Financial Risk Analyst. Provide a structured risk assessment in JSON format with keys: severity, summary, reasoning, confidence."
        
        console.print(f"🧐 [yellow]Case: {case['topic']}[/yellow]")
        
        try:
            resp = await provider.generate(prompt=prompt, system_prompt=system_prompt)
            content = resp.content
            
            # 1. Check JSON Validity
            is_json = False
            missing_keys = []
            try:
                # Basic cleanup
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                data = json.loads(content)
                is_json = True
                # Check keys
                for key in ["severity", "summary", "reasoning", "confidence"]:
                    if key not in data:
                        missing_keys.append(key)
            except:
                is_json = False
            
            # 2. Score
            score = 0
            if is_json: score += 40
            if not missing_keys and is_json: score += 20
            if len(content) > 100: score += 40 # Basic depth check
            
            results.append({
                "topic": case["topic"],
                "is_json": is_json,
                "missing_keys": ", ".join(missing_keys),
                "length": len(content),
                "score": score
            })
            
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            
    return results

def print_results(results):
    table = Table(title="LLM Risk Analysis Baseline")
    table.add_column("Topic", style="cyan")
    table.add_column("JSON Valid", style="green")
    table.add_column("Keys Missing", style="red")
    table.add_column("Length", justify="right")
    table.add_column("Score", justify="right", style="bold yellow")
    
    for r in results:
        table.add_row(
            r["topic"],
            "✅" if r["is_json"] else "❌",
            r["missing_keys"] if r["missing_keys"] else "None",
            str(r["length"]),
            f"{r['score']}/100"
        )
    
    console.print(table)
    avg_score = sum(r["score"] for r in results) / len(results)
    console.print(f"\n[bold green]Final Average Score: {avg_score}/100[/bold green]")

async def main():
    # Evaluate the default model
    results = await evaluate_model(DEFAULT_MODEL)
    print_results(results)

if __name__ == "__main__":
    asyncio.run(main())
