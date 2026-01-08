"""Delta analysis to compare risk assessments."""

from typing import Dict, Any, List

def calculate_risk_delta(baseline: Dict[str, Any], scenario: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compare baseline risk to scenario risk.
    """
    severity_map = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    
    base_sev = baseline.get("severity", "unknown").lower()
    scen_sev = scenario.get("severity", "unknown").lower()
    
    base_score = severity_map.get(base_sev, 0)
    scen_score = severity_map.get(scen_sev, 0)
    
    delta_score = scen_score - base_score
    
    change_type = "unchanged"
    if delta_score > 0:
        change_type = "worsened"
    elif delta_score < 0:
        change_type = "improved"
        
    return {
        "change_type": change_type,
        "delta_score": delta_score,
        "from_severity": base_sev,
        "to_severity": scen_sev,
        "impact_analysis": scenario.get("impact_analysis", "No analysis provided")
    }
