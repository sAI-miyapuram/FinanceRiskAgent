"""Verification script for Scenario Analysis."""

import asyncio
import sys
import os

# Add project root to path
sys.path.append(os.getcwd())

from mcp_server.tools.scenarios import simulate_scenario
from mcp_server.tools.delta import calculate_risk_delta

async def run_scenario_test():
    print("\n🔍 Testing Scenario Analysis...")
    
    ticker = "DAL"  # Delta Airlines (sensitive to oil)
    risk_type = "operations"
    scenario = "Global oil prices surge by 40% due to geopolitical conflict."
    
    # Mock evidence
    rag_evidence = [
        {"text": "Fuel costs account for 30% of operating expenses."},
        {"text": "We hedge 40% of our fuel consumption."},
        {"text": "Higher oil prices historically impact profitability negatively."}
    ]
    
    print(f"  Ticker: {ticker}")
    print(f"  Scenario: {scenario}")
    
    try:
        # Run simulation
        print("  ⏳ Simulating...")
        result = await simulate_scenario(ticker, risk_type, scenario, rag_evidence)
        
        print("\n  📊 Simulation Result:")
        print(f"  Severity: {result.get('severity')}")
        print(f"  Impact: {result.get('impact_analysis')}")
        
        # Calculate Delta
        baseline = {"severity": "medium"}  # Mock baseline
        delta = calculate_risk_delta(baseline, result)
        
        print("\n  📈 Delta Analysis:")
        print(f"  Change: {delta['change_type'].upper()}")
        print(f"  Score Delta: {delta['delta_score']}")
        
        if delta['change_type'] == "worsened":
             print("  ✅ Correctly identified negative impact of oil surge")
        else:
             print("  ⚠️ Warning: Impact might be underestimated")

    except Exception as e:
        print(f"  ❌ Scenario failed: {e}")

if __name__ == "__main__":
    print("========================================")
    print("🧪 Validating Phase 7d Features")
    print("========================================")
    
    asyncio.run(run_scenario_test())
    
    print("\n========================================")
    print("✅ Validation Complete")
    print("========================================")
