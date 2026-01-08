"""Aggregate signals and sentiment tools."""

from typing import Dict, Any, List
import statistics

def calculate_composite_score(risks: List[Dict[str, Any]], market_data: Dict[str, Any] = None) -> Dict[str, Any]:
    """Calculate a composite risk score (0-100) based on all available data."""
    try:
        if not risks:
            return {"score": 0, "rating": "Low Risk"}
            
        severity_weights = {
            "low": 10,
            "medium": 30,
            "high": 60,
            "critical": 90
        }
        
        scores = []
        for risk in risks:
            weight = severity_weights.get(risk["severity"], 10)
            confidence = risk.get("confidence", 0.5)
            # Higher confidence in a high severity item increases the composite score
            scores.append(weight * confidence)
            
        avg_score = statistics.mean(scores) if scores else 0
        
        # Adjust for market factors if available
        market_adjustment = 0
        if market_data:
            # Beta > 1.5 adds risk
            beta = market_data.get("beta", 1.0)
            if beta and beta > 1.5:
                market_adjustment += 10
            
            # Profit margins < 0 adds risk
            margins = market_data.get("profitMargins", 0.1)
            if margins and margins < 0:
                market_adjustment += 15
                
        final_score = min(100, max(0, avg_score + market_adjustment))
        
        rating = "Low Risk"
        if final_score > 75: rating = "Critical Risk"
        elif final_score > 50: rating = "High Risk"
        elif final_score > 25: rating = "Moderate Risk"
        
        return {
            "composite_score": round(final_score, 2),
            "rating": rating,
            "components": {
                "avg_internal_risk": round(avg_score, 2),
                "market_adjustment": market_adjustment
            }
        }
    except Exception as e:
        raise e

def identify_pivotal_events(news: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Identify key news events that might impact risk profile."""
    # MVP: Simple keyword matching on titles
    keywords = ["lawsuit", "antitrust", "recall", "layoff", "shortage", "guidance", "missed"]
    
    events = []
    for item in news:
        title = item.get("title", "").lower()
        for kw in keywords:
            if kw in title:
                events.append({
                    "event_type": kw,
                    "title": item["title"],
                    "link": item["link"],
                    "date": item.get("date")
                })
                break
                
    return {
        "pivotal_events_found": len(events),
        "events": events
    }
