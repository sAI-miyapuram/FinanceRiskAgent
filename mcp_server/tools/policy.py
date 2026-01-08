"""Risk policy enforcement tools."""

from typing import Dict, Any, List

# Default risk policies for the platform
DEFAULT_POLICIES = {
    "liquidity": {
        "max_debt_to_equity": 2.0,
        "min_current_ratio": 1.0,
        "description": "Debt-to-equity should not exceed 2.0 and current ratio should be above 1.0."
    },
    "concentration": {
        "max_single_customer_revenue_pct": 10.0,
        "description": "No single customer should account for more than 10% of revenue."
    },
    "general": {
        "min_confidence_threshold": 0.4,
        "description": "Analyst confidence must be at least 40% for a risk to be considered valid."
    }
}

def check_policy_compliance(risks: List[Dict[str, Any]], market_data: Dict[str, Any] = None) -> Dict[str, Any]:
    """Check a list of risks and market data against defined policies."""
    violations = []
    recommendations = []
    
    # 1. Check confidence threshold
    min_conf = DEFAULT_POLICIES["general"]["min_confidence_threshold"]
    for risk in risks:
        if risk.get("confidence", 0) < min_conf:
            violations.append({
                "policy": "low_confidence",
                "risk_type": risk["risk_type"],
                "message": f"Risk confidence ({risk['confidence']}) is below platform threshold of {min_conf}."
            })
            
    # 2. Check debt-to-equity if market data provided
    if market_data and "debtToEquity" in market_data:
        max_d2e = DEFAULT_POLICIES["liquidity"]["max_debt_to_equity"]
        d2e = market_data["debtToEquity"]
        if d2e and d2e > max_d2e:
            violations.append({
                "policy": "high_leverage",
                "message": f"Debt-to-Equity ratio ({d2e}) exceeds policy limit of {max_d2e}."
            })
            recommendations.append("Investigate debt structure and maturity profile in next 10-K.")

    # 3. Check for high severity risks with low evidence
    for risk in risks:
        if risk.get("severity") in ["high", "critical"] and len(risk.get("evidence", [])) < 3:
            violations.append({
                "policy": "weak_evidence_high_severity",
                "risk_type": risk["risk_type"],
                "message": "High/Critical severity risk reported with fewer than 3 evidence chunks."
            })
            
    return {
        "is_compliant": len(violations) == 0,
        "violations": violations,
        "recommendations": recommendations,
        "policies_checked": list(DEFAULT_POLICIES.keys())
    }

def get_platform_policies() -> Dict[str, Any]:
    """Retrieve the current platform risk policies."""
    return DEFAULT_POLICIES
