"""Scenario analysis tool for financial risk simulation."""

import json
from typing import Dict, Any, List
from ..llm.providers import get_provider
from ..config import settings
from ..tools.risk import assess_risk

def parse_scenario(scenario_description: str) -> Dict[str, Any]:
    """Use LLM to parse scenario into parameter overrides."""
    
    # We use a simple LLM call to interpret the scenario
    # In a real system, this might return specific financial metrics to override
    # For now, we will return a "scenario_context" string to inject into the risk analysis
    
    return {"scenario_context": scenario_description}

async def simulate_scenario(
    ticker: str, 
    risk_type: str, 
    scenario: str,
    rag_evidence: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Simulate risk assessment under a specific scenario.
    """
    provider = get_provider(settings.ollama_model.replace(":latest", ""))
    
    # Construct evidence text
    evidence_text = ""
    for i, item in enumerate(rag_evidence[:5]):
        evidence_text += f"--- EVIDENCE {i+1} ---\n{item['text'][:500]}\n"

    prompt = f"""Analyze the '{risk_type}' risk for {ticker} under the following SCENARIO.

SCENARIO: {scenario}

Base Evidence:
{evidence_text}

Assess how this scenario impacts the risk level compared to a normal baseline.
Return JSON:
{{
  "severity": "low/medium/high/critical",
  "impact_analysis": "How the scenario changes the risk profile",
  "key_vulnerabilities": ["vulnerability 1", "vulnerability 2"]
}}"""

    system_prompt = "You are a senior risk simulator."
    
    try:
        response = await provider.generate(prompt, system_prompt)
        content = response.content
        
        result = {
            "severity": "unknown", 
            "impact_analysis": "Failed to parse",
            "key_vulnerabilities": []
        }
        
        if "{" in content:
            try:
                json_str = content[content.find("{"):content.rfind("}")+1]
                result = json.loads(json_str)
            except:
                pass
                
        return result
        
    except Exception as e:
        return {"error": str(e)}
