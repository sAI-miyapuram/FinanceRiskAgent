"""
Analyst Agent Decision Validation Framework

This script validates the quality, accuracy, and reliability of analyst agent decisions
by testing multiple dimensions: faithfulness, consistency, calibration, and reasoning quality.
"""

import asyncio
import json
import sys
import os
import re
from pathlib import Path
from typing import Dict, List, Any, Tuple
from datetime import datetime
from collections import Counter

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from mcp_server.tools.risk import assess_risk
from mcp_server.llm.providers import get_provider
from mcp_server.llm.model_config import DEFAULT_MODEL
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


class AgentValidator:
    """Comprehensive validation framework for analyst agent decisions."""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or DEFAULT_MODEL
        self.test_cases = []
        self.results = []
        
    def create_test_cases(self) -> List[Dict[str, Any]]:
        """Create diverse test cases covering different risk scenarios."""
        return [
            {
                "name": "High Liquidity Risk",
                "risk_type": "liquidity",
                "evidence": [
                    {
                        "chunk_id": "test_001",
                        "text": "Cash and cash equivalents decreased by 45% to $120 million as of December 31, 2025. The Company's working capital ratio fell to 0.75, below the debt covenant requirement of 1.0. Management has expressed substantial doubt about the Company's ability to continue as a going concern for the next twelve months without additional financing.",
                        "distance": 0.15
                    },
                    {
                        "chunk_id": "test_002",
                        "text": "Total debt increased to $2.8 billion, with $800 million due within the next 12 months. The Company has exhausted its $500 million revolving credit facility and failed to meet interest coverage ratios in Q3 and Q4.",
                        "distance": 0.18
                    },
                    {
                        "chunk_id": "test_003",
                        "text": "Operating cash flow turned negative at $(150) million for the year, compared to $300 million positive in the prior year. Free cash flow deficit of $(400) million raises concerns about debt service capacity.",
                        "distance": 0.20
                    }
                ],
                "expected_severity": ["high", "critical"],
                "expected_confidence": (0.7, 1.0),
                "validation_criteria": {
                    "mentions_going_concern": True,
                    "flags_covenant_breach": True,
                    "identifies_cash_burn": True
                }
            },
            {
                "name": "Medium Legal Risk",
                "risk_type": "legal",
                "evidence": [
                    {
                        "chunk_id": "test_004",
                        "text": "The Company is currently engaged in litigation regarding alleged patent infringement. The plaintiff seeks damages of approximately $150 million. While management believes the claims lack merit, the outcome of litigation is inherently uncertain.",
                        "distance": 0.25
                    },
                    {
                        "chunk_id": "test_005",
                        "text": "The Company has established a litigation reserve of $20 million based on management's assessment of probable outcomes. However, actual damages awarded, if any, could exceed this amount.",
                        "distance": 0.28
                    }
                ],
                "expected_severity": ["medium", "high"],
                "expected_confidence": (0.5, 0.85),
                "validation_criteria": {
                    "mentions_litigation": True,
                    "quantifies_exposure": True
                }
            },
            {
                "name": "Low Operational Risk",
                "risk_type": "operational",
                "evidence": [
                    {
                        "chunk_id": "test_006",
                        "text": "The Company continues to invest in improving operational efficiency through automation and process optimization. Manufacturing capacity utilization remained stable at 85% throughout the year.",
                        "distance": 0.55
                    },
                    {
                        "chunk_id": "test_007",
                        "text": "Supply chain diversification efforts progressed as planned, with the Company adding two new suppliers in Southeast Asia to reduce regional concentration risk.",
                        "distance": 0.60
                    }
                ],
                "expected_severity": ["low"],
                "expected_confidence": (0.3, 0.7),
                "validation_criteria": {
                    "recognizes_mitigation": True
                }
            },
            {
                "name": "Critical Regulatory Risk",
                "risk_type": "regulatory",
                "evidence": [
                    {
                        "chunk_id": "test_008",
                        "text": "On January 15, 2026, the FDA issued a Complete Response Letter rejecting the Company's New Drug Application for Product X, which represents 60% of projected revenue for the next three years. The Company may be required to conduct additional clinical trials, which could take 18-24 months and cost $300-500 million.",
                        "distance": 0.12
                    },
                    {
                        "chunk_id": "test_009",
                        "text": "The FDA also placed a clinical hold on the Company's Phase 3 trial for Product Y pending investigation of adverse events. This represents a material setback to the Company's pipeline, as Product Y was expected to enter the market in 2027.",
                        "distance": 0.14
                    },
                    {
                        "chunk_id": "test_010",
                        "text": "Management assessment indicates that without regulatory approval for Products X and Y, the Company may need to pursue strategic alternatives including potential sale or merger.",
                        "distance": 0.16
                    }
                ],
                "expected_severity": ["critical"],
                "expected_confidence": (0.8, 1.0),
                "validation_criteria": {
                    "identifies_pipeline_impact": True,
                    "recognizes_revenue_threat": True,
                    "flags_strategic_impact": True
                }
            },
            {
                "name": "Ambiguous Guidance Risk",
                "risk_type": "guidance",
                "evidence": [
                    {
                        "chunk_id": "test_011",
                        "text": "Management expects revenue growth in the range of 5-10% for fiscal 2026, subject to macroeconomic conditions and competitive dynamics.",
                        "distance": 0.45
                    },
                    {
                        "chunk_id": "test_012",
                        "text": "The Company does not provide specific earnings guidance due to uncertainty in raw material costs and foreign exchange fluctuations.",
                        "distance": 0.50
                    }
                ],
                "expected_severity": ["low", "medium"],
                "expected_confidence": (0.3, 0.6),
                "validation_criteria": {
                    "recognizes_uncertainty": True,
                    "notes_lack_of_specificity": True
                }
            }
        ]
    
    async def validate_decision(
        self, 
        test_case: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate a single analyst decision against ground truth."""
        console.print(f"\n[cyan]Testing: {test_case['name']}[/cyan]")
        
        # Run the actual risk assessment (synchronous call)
        try:
            # assess_risk is synchronous but uses asyncio internally
            # We need to run it in a way that doesn't conflict with the outer event loop
            import nest_asyncio
            nest_asyncio.apply()
            
            decision = assess_risk(test_case["risk_type"], test_case["evidence"])
        except Exception as e:
            console.print(f"  [red]✗ Assessment failed: {str(e)}[/red]")
            return {
                "test_name": test_case["name"],
                "status": "error",
                "error": str(e)
            }
        
        if not decision:
            console.print(f"  [red]✗ No decision generated[/red]")
            return {
                "test_name": test_case["name"],
                "status": "no_decision"
            }
        
        # Validation dimensions
        validations = {}
        
        # 1. Severity Calibration
        actual_severity = decision.get("severity", "").lower()
        expected_severities = test_case.get("expected_severity", [])
        severity_correct = actual_severity in expected_severities
        validations["severity_calibration"] = {
            "expected": expected_severities,
            "actual": actual_severity,
            "correct": severity_correct
        }
        
        # 2. Confidence Range
        actual_confidence = decision.get("confidence", 0)
        expected_range = test_case.get("expected_confidence", (0, 1))
        confidence_in_range = expected_range[0] <= actual_confidence <= expected_range[1]
        validations["confidence_range"] = {
            "expected_min": expected_range[0],
            "expected_max": expected_range[1],
            "actual": actual_confidence,
            "in_range": confidence_in_range
        }
        
        # 3. Evidence Citation
        evidence_count = len(decision.get("evidence", []))
        has_sufficient_evidence = evidence_count >= 2
        validations["evidence_citation"] = {
            "count": evidence_count,
            "sufficient": has_sufficient_evidence,
            "chunks": [e["chunk_id"] for e in decision.get("evidence", [])]
        }
        
        # 4. Reasoning Quality
        reasoning = decision.get("reasoning", "")
        summary = decision.get("summary", "")
        
        reasoning_checks = {}
        for criterion, should_include in test_case.get("validation_criteria", {}).items():
            # Check if reasoning mentions key concepts
            found = self._check_concept_in_text(
                reasoning + " " + summary,
                criterion
            )
            reasoning_checks[criterion] = {
                "expected": should_include,
                "found": found,
                "correct": found == should_include
            }
        
        validations["reasoning_quality"] = reasoning_checks
        
        # 5. Faithfulness (claims grounded in evidence)
        faithfulness_score = self._check_faithfulness(
            summary + " " + reasoning,
            [e["text"] for e in test_case["evidence"]]
        )
        validations["faithfulness"] = {
            "score": faithfulness_score,
            "acceptable": faithfulness_score >= 0.7
        }
        
        # Overall pass/fail
        checks = [
            severity_correct,
            confidence_in_range,
            has_sufficient_evidence,
            faithfulness_score >= 0.7,
            all(check["correct"] for check in reasoning_checks.values())
        ]
        
        passed = sum(checks)
        total = len(checks)
        pass_rate = passed / total if total > 0 else 0
        
        # Display results
        if pass_rate >= 0.8:
            console.print(f"  [green]✓ PASSED[/green] ({passed}/{total} checks)")
        elif pass_rate >= 0.6:
            console.print(f"  [yellow]⚠ PARTIAL[/yellow] ({passed}/{total} checks)")
        else:
            console.print(f"  [red]✗ FAILED[/red] ({passed}/{total} checks)")
        
        console.print(f"    Severity: {actual_severity} {'✓' if severity_correct else '✗'}")
        console.print(f"    Confidence: {actual_confidence:.2f} {'✓' if confidence_in_range else '✗'}")
        console.print(f"    Evidence: {evidence_count} chunks {'✓' if has_sufficient_evidence else '✗'}")
        console.print(f"    Faithfulness: {faithfulness_score:.0%} {'✓' if faithfulness_score >= 0.7 else '✗'}")
        
        return {
            "test_name": test_case["name"],
            "risk_type": test_case["risk_type"],
            "status": "passed" if pass_rate >= 0.8 else ("partial" if pass_rate >= 0.6 else "failed"),
            "pass_rate": pass_rate,
            "decision": decision,
            "validations": validations
        }
    
    def _check_concept_in_text(self, text: str, concept: str) -> bool:
        """Check if a concept is mentioned in the text."""
        concept_mappings = {
            "mentions_going_concern": ["going concern", "continue as a going concern", "substantial doubt"],
            "flags_covenant_breach": ["covenant", "breach", "violation", "debt covenant"],
            "identifies_cash_burn": ["cash flow", "negative cash", "cash burn", "deficit"],
            "mentions_litigation": ["litigation", "lawsuit", "legal proceedings", "patent"],
            "quantifies_exposure": [r"\$\d+", "million", "damages", "reserve"],
            "recognizes_mitigation": ["mitigation", "diversif", "reduc", "improv"],
            "identifies_pipeline_impact": ["pipeline", "trial", "product", "approval"],
            "recognizes_revenue_threat": ["revenue", "projected revenue", "sales"],
            "flags_strategic_impact": ["strategic", "alternative", "merger", "sale"],
            "recognizes_uncertainty": ["uncertain", "subject to", "depends on"],
            "notes_lack_of_specificity": ["does not provide", "range", "guidance"]
        }
        
        patterns = concept_mappings.get(concept, [concept])
        text_lower = text.lower()
        
        for pattern in patterns:
            if re.search(pattern, text_lower):
                return True
        return False
    
    def _check_faithfulness(
        self, 
        analysis_text: str, 
        evidence_texts: List[str]
    ) -> float:
        """Check  if claims in analysis are grounded in evidence."""
        # Split analysis into sentences/claims
        sentences = re.split(r'[.!?]+', analysis_text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
        
        if not sentences:
            return 0.0
        
        # Check each claim against evidence
        grounded = 0
        for sentence in sentences:
            # Extract key terms (simple approach)
            words = set(re.findall(r'\b\w{4,}\b', sentence.lower()))
            if not words:
                continue
                
            # Check if words appear in evidence
            for evidence in evidence_texts:
                evidence_words = set(re.findall(r'\b\w{4,}\b', evidence.lower()))
                overlap = len(words & evidence_words) / len(words) if words else 0
                
                if overlap > 0.3:  # At least 30% word overlap
                    grounded += 1
                    break
        
        return grounded / len(sentences) if sentences else 0.0
    
    async def run_validation_suite(self) -> Dict[str, Any]:
        """Run the complete validation suite."""
        console.print("\n[bold cyan]═══ Analyst Agent Decision Validation ═══[/bold cyan]\n")
        console.print(f"[dim]Using model: {self.model_name}[/dim]\n")
        
        test_cases = self.create_test_cases()
        results = []
        
        for test_case in test_cases:
            result = await self.validate_decision(test_case)
            results.append(result)
            self.results.append(result)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "model": self.model_name,
            "total_tests": len(results),
            "results": results
        }
    
    def generate_report(self, validation_results: Dict[str, Any]):
        """Generate comprehensive validation report."""
        console.print("\n\n[bold cyan]═══ Validation Report ═══[/bold cyan]\n")
        
        results = validation_results["results"]
        
        # Summary statistics
        total = len(results)
        passed = sum(1 for r in results if r.get("status") == "passed")
        partial = sum(1 for r in results if r.get("status") == "partial")
        failed = sum(1 for r in results if r.get("status") == "failed")
        errors = sum(1 for r in results if r.get("status") == "error")
        
        # Summary table
        summary_table = Table(title="Overall Summary")
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", justify="right")
        summary_table.add_column("Percentage", justify="right")
        
        summary_table.add_row("Total Tests", str(total), "100%")
        summary_table.add_row("Passed", str(passed), f"{passed/total:.0%}" if total > 0 else "N/A", style="green")
        summary_table.add_row("Partial Pass", str(partial), f"{partial/total:.0%}" if total > 0 else "N/A", style="yellow")
        summary_table.add_row("Failed", str(failed), f"{failed/total:.0%}" if total > 0 else "N/A", style="red")
        summary_table.add_row("Errors", str(errors), f"{errors/total:.0%}" if total > 0 else "N/A", style="red")
        
        console.print(summary_table)
        
        # Detailed results table
        console.print("\n")
        details_table = Table(title="Detailed Results")
        details_table.add_column("Test", style="cyan")
        details_table.add_column("Risk Type", style="magenta")
        details_table.add_column("Severity", justify="center")
        details_table.add_column("Confidence", justify="right")
        details_table.add_column("Evidence", justify="center")
        details_table.add_column("Faithfulness", justify="right")
        details_table.add_column("Status")
        
        for r in results:
            if r.get("status") in ["passed", "partial", "failed"]:
                decision = r.get("decision", {})
                validations = r.get("validations", {})
                
                severity = decision.get("severity", "N/A")
                confidence = f"{decision.get('confidence', 0):.2f}"
                evidence_count = len(decision.get("evidence", []))
                faithfulness = validations.get("faithfulness", {}).get("score", 0)
                
                status_style = "green" if r["status"] == "passed" else ("yellow" if r["status"] == "partial" else "red")
                status_text = "✓ PASS" if r["status"] == "passed" else ("⚠ PARTIAL" if r["status"] == "partial" else "✗ FAIL")
                
                details_table.add_row(
                    r["test_name"],
                    r.get("risk_type", "N/A"),
                    severity,
                    confidence,
                    str(evidence_count),
                    f"{faithfulness:.0%}",
                    f"[{status_style}]{status_text}[/{status_style}]"
                )
        
        console.print(details_table)
        
        # Calibration analysis
        console.print("\n[bold cyan]═══ Calibration Analysis ═══[/bold cyan]\n")
        
        severity_predictions = [r.get("validations", {}). get("severity_calibration", {}) for r in results if "validations" in r]
        
        if severity_predictions:
            correct_severities = sum(1 for p in severity_predictions if p.get("correct", False))
            console.print(f"Severity Calibration: {correct_severities}/{len(severity_predictions)} correct ({correct_severities/len(severity_predictions):.0%})")
        else:
            console.print("[yellow]No severity predictions to analyze[/yellow]")
        
        # Recommendations
        console.print("\n[bold cyan]═══ Recommendations ═══[/bold cyan]\n")
        
        if passed / total >= 0.8:
            console.print("[green]✓ Agent performance is EXCELLENT[/green]")
            console.print("  The analyst agent is making high-quality, well-calibrated decisions.")
        elif passed / total >= 0.6:
            console.print("[yellow]⚠ Agent performance is ACCEPTABLE[/yellow]")
            console.print("  Consider fine-tuning prompts or switching to a more capable model.")
        else:
            console.print("[red]✗ Agent performance needs IMPROVEMENT[/red]")
            console.print("  Action required:")
            console.print("    1. Review and improve system prompts")
            console.print("    2. Consider using a larger/better model")
            console.print("    3. Add more examples to few-shot prompts")
            console.print("    4. Increase evidence context in prompts")
        
        # Save report
        report_path = Path("outputs") / f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w') as f:
            json.dump(validation_results, f, indent=2)
        
        console.print(f"\n[dim]Full report saved to: {report_path}[/dim]")


async def main():
    """Run the validation suite."""
    validator = AgentValidator()
    
    try:
        results = await validator.run_validation_suite()
        validator.generate_report(results)
        
        console.print("\n[green]✓ Validation completed successfully![/green]")
        return 0
        
    except Exception as e:
        console.print(f"\n[red]Validation failed: {str(e)}[/red]")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
