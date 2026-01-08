import httpx
import json
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import re
from collections import Counter
from ..config import settings
from ..llm.providers import MultiModelProvider, get_provider
from ..llm.model_config import MODEL_CONFIGS, ENSEMBLE_MODELS, DEFAULT_MODEL, FALLBACK_CHAIN

# Initialize provider for fast analysis
_provider = None

def get_risk_provider():
    """Get or create the optimized risk provider with fallback chain."""
    global _provider
    if _provider is None:
        
        # Try to load models from fallback chain
        for model_name in FALLBACK_CHAIN:
            try:
                if model_name in MODEL_CONFIGS:
                    _provider = get_provider(model_name)
                    print(f"✓ Loaded risk provider: {model_name}")
                    break
            except Exception as e:
                print(f"⚠ Failed to load {model_name}: {str(e)}, trying next...")
                continue
        
        if _provider is None:
            # Ultimate fallback - use any available provider
            _provider = get_provider(DEFAULT_MODEL)
    
    return _provider

async def llm_analyze_async(
    prompt: str,
    system_prompt: str = "",
    use_ensemble: bool = False
) -> Dict[str, Any]:
    """Analyze using the optimized LLM provider."""
    provider = get_risk_provider()
    
    response = await provider.generate(prompt, system_prompt)
    return {
        "content": response.content,
        "model": response.model,
        "latency_ms": response.latency_ms,
        "cached": response.cached
    }

def llm_analyze(prompt: str, system_prompt: str = "", use_ensemble: bool = False) -> Dict[str, Any]:
    """Synchronous wrapper for LLM analysis."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(llm_analyze_async(prompt, system_prompt, use_ensemble))

def apply_quality_gate(evidence: List[Dict[str, Any]], confidence: float, min_evidence: int = 2) -> tuple[float, bool]:
    evidence_count = len(evidence)
    if evidence_count < min_evidence:
        adjusted_confidence = confidence * 0.5
        needs_review = True
    else:
        adjusted_confidence = confidence
        needs_review = False
    return adjusted_confidence, needs_review


def assess_risk(risk_type: str, rag_items: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    if not rag_items:
        return None
    
    evidence = []
    excerpts_text = ""
    # Increased context from 5 to 10 to provide better ground truth
    for i, item in enumerate(rag_items[:10]):
        evidence.append({
            "chunk_id": item["chunk_id"],
            "relevance_score": 1.0 - item["distance"],
            "excerpt": item["text"][:500]
        })
        excerpts_text += f"--- EVIDENCE {i+1} [{item['chunk_id']}] ---\n{item['text'][:500]}\n"
    
    if not evidence:
        return None
    
    # Heuristic baseline
    avg_relevance = sum(e["relevance_score"] for e in evidence) / len(evidence)
    base_confidence = min(avg_relevance, 0.95)
    
    # Enhanced keyword-based pre-screening for severity
    evidence_text_lower = excerpts_text.lower()
    
    # Critical indicators (set minimum floor)
    critical_keywords = [
        "going concern", "substantial doubt", "bankruptcy", "insolvency", "cease operations",
        "wind down", "liquidation", "total loss", "business continuity", "material weakness",
        "regulatory shutdown", "license revoked", "business failure", "existential threat",
        "defaulted", "foreclosure", "collapse"
    ]
    
    high_keywords = [
        "materially adverse", "significant impact", "severe", "material breach", 
        "covenant violation", "default", "major litigation", "class action",
        "regulatory investigation", "criminal", "material impairment", "going concern doubt",
        "negative cash flow", "debt restructuring", "layoffs", "plant closure",
        "lawsuit", "breached", "failed to"
    ]
    
    low_keywords = [
        "routine", "minor", "immaterial", "well-positioned", "strong liquidity",
        "adequate reserves", "competitive", "standard industry", "diversified",
        "strive to", "maintain", "normal", "standard", "standard practice"
    ]
    
    # Determine severity floor based on keywords
    has_critical = any(keyword in evidence_text_lower for keyword in critical_keywords)
    has_high = any(keyword in evidence_text_lower for keyword in high_keywords)
    has_low = any(keyword in evidence_text_lower for keyword in low_keywords)
    
    # LLM-powered Analysis with balanced calibration
    prompt = f"""Provide a precise risk analysis for '{risk_type.upper()}' based on SEC filings.

EVIDENCE:
{excerpts_text}

Respond in JSON:
{{
  "threat_score": <1-10>,
  "severity": "<low|medium|high|critical>",
  "summary": "<1-2 sentence summary>",
  "reasoning": "<concise evidence-based justification>"
}}

SCORING GUIDE:
- 1-3 (LOW): Routine operations, standard competition, well-mitigated risks.
- 4-6 (MEDIUM): Notable issues requiring monitoring, moderate financial impact.
- 7-8 (HIGH): Significant threats, material litigation, major business disruption.
- 9-10 (CRITICAL): Existential threats, bankruptcy risk, business failure.

INSTRUCTION: Use the full range. If the evidence is routine or positive, use LOW. If it indicates severe distress, use HIGH/CRITICAL. Only use MEDIUM if the threat is moderate but not existential.

RESPOND WITH JSON ONLY."""

    system_prompt = "You are an Expert Financial Risk Analyst. Your goal is to provide a balanced, evidence-based assessment of risks mentioned in SEC filings. Distinguish clearly between existential threats, significant material risks, and routine business challenges."
    
    # Try multi-model analysis if configured
    use_ensemble = getattr(settings, 'use_ensemble', False)
    llm_result = llm_analyze(prompt, system_prompt, use_ensemble=use_ensemble)
    
    severity = "low"
    summary = "Assessment pending"
    reasoning = "Analysis in progress"
    threat_score = 0
    model_votes = {}
    
    def parse_llm_json(content):
        """Robustly parse JSON from LLM output, with regex fallback."""
        
        # 1. Try standard JSON extraction
        try:
            if "{" in content and "}" in content:
                json_str = content[content.find("{"):content.rfind("}")+1]
                # Fix common issues: escaped newlines that break json
                json_str = json_str.replace("\n", " ")
                return json.loads(json_str)
        except:
            pass
            
        # 2. Regex fallback
        data = {}
        
        # Extract threat score
        ts_match = re.search(r'[\'"]?threat_score[\'"]?\s*:\s*[\'"]?(\d+)[\'"]?', content)
        if ts_match:
            data["threat_score"] = int(ts_match.group(1))
            
        # Extract severity (key can be single/double quoted or unquoted, value captured in quotes)
        sev_match = re.search(r'[\'"]?severity[\'"]?\s*:\s*[\'"]([^\'"]+)[\'"]', content, re.IGNORECASE)
        if sev_match:
            data["severity"] = sev_match.group(1).lower()
        
        # Extract summary
        sum_match = re.search(r'[\'"]?summary[\'"]?\s*:\s*[\'"]([^\'"]+)[\'"]', content, re.IGNORECASE)
        if sum_match:
            data["summary"] = sum_match.group(1)
            
        # Extract reasoning
        rsn_match = re.search(r'[\'"]?reasoning[\'"]?\s*:\s*[\'"]([^\'"]+)[\'"]', content, re.IGNORECASE)
        if rsn_match:
            data["reasoning"] = rsn_match.group(1)
            
        if data:
            return data
            
        raise ValueError("Could not extract fields from LLM response")

    try:
        if "responses" in llm_result:
            # Ensemble mode - parse all responses and vote
            severity_votes = []
            summaries = []
            reasonings = []
            
            for resp in llm_result["responses"]:
                try:
                    data = parse_llm_json(resp["content"])
                    sev = data.get("severity", "low").lower()
                    severity_votes.append(sev)
                    summaries.append(data.get("summary", ""))
                    reasonings.append(data.get("reasoning", ""))
                    model_votes[resp["model"]] = sev
                except:
                    continue
            
            # Consensus voting (majority wins)
            if severity_votes:
                vote_counts = Counter(severity_votes)
                severity = vote_counts.most_common(1)[0][0]
                
                # Use summary from model that voted for consensus
                consensus_idx = severity_votes.index(severity)
                summary = summaries[consensus_idx] if consensus_idx < len(summaries) else summary
                reasoning = f"Ensemble consensus ({llm_result['model_count']} models): {dict(vote_counts)}. "
                reasoning += reasonings[consensus_idx] if consensus_idx < len(reasonings) else ""
                
                # Check for disagreement
                if len(vote_counts) > 1:
                    reasoning += f" | DISAGREEMENT: Models voted {dict(vote_counts)}"
        
        else:
            # Single model mode
            try:
                data = parse_llm_json(llm_result.get("content", ""))
                severity = data.get("severity", "low").lower()
                summary = data.get("summary", summary)
                threat_score = data.get("threat_score", "N/A")
                reasoning = f"[Threat Score: {threat_score}/10] " + data.get("reasoning", reasoning)
                reasoning += f" (Model: {llm_result.get('model', 'unknown')})"
            except Exception as parse_err:
                 # If parsing totally fails, use heuristic but keep the content as reasoning context if possible
                 reasoning = f"Analysis unavailable. Raw output: {llm_result.get('content', '')[:100]}... Error: {str(parse_err)}"
                
    except Exception as e:
        # Heuristic fallback - more aggressive thresholds
        if avg_relevance > 0.65 or len(evidence) >= 8:
            severity = "high"
        elif avg_relevance > 0.45:
            severity = "medium"
        reasoning = f"Heuristic assessment (Relevance: {avg_relevance:.2f}). Error: {str(e)}"
    
    # Decisive calibration (Modified for 1B models)
    try:
        ts = int(threat_score) if str(threat_score).isdigit() else 0
        if ts > 0:
            # Shifted thresholds: 1B models are often conservative (safe-betting at 5-6)
            # Decisive but balanced thresholds
            if ts >= 9: severity = "critical"
            elif ts >= 6: severity = "high"
            elif ts >= 4: severity = "medium"
            else: severity = "low"
    except:
        pass

    # Redetermine flags with expanded lists (in case they shifted during analysis)
    evidence_text_lower = excerpts_text.lower()
    has_critical = any(kw in evidence_text_lower for kw in critical_keywords)
    has_high = any(kw in evidence_text_lower for kw in high_keywords)

    # CRITICAL FIX: Keyword-based severity override
    severity_override = None
    override_reason = ""
    
    if has_critical:
        # Mandatory Upgrade to Critical
        if severity in ["low", "medium", "high"]:
            severity_override = "critical"
            override_reason = f" | AUTO-ADJUST: Critical keywords detected - upgraded from '{severity}' to 'critical'"
    
    elif has_high:
        # Mandatory Upgrade to High
        if severity in ["low", "medium"]:
            severity_override = "high"
            override_reason = f" | AUTO-ADJUST: Severe risk language detected - upgraded from '{severity}' to 'high'"
    
    elif has_low and severity in ["high", "critical"]:
        # NEW: Allow downgrading if it's clearly low-risk language and model missed it
        # Only downgrade if score is also relatively low (below 8)
        try:
            ts = int(threat_score) if str(threat_score).isdigit() else 0
            if ts < 8:
                severity_override = "low"
                override_reason = f" | AUTO-ADJUST: Routine business language detected - downgraded from '{severity}' to 'low'"
        except:
            pass
    
    # Apply override if set
    if severity_override:
        severity = severity_override
        reasoning += override_reason

    # Apply Quality Gate
    adjusted_confidence, needs_review = apply_quality_gate(evidence, base_confidence)
    
    if needs_review:
        reasoning += " | QUALITY GATE: Insufficient evidence - flagged for manual review."
    
    return {
        "risk_type": risk_type,
        "severity": severity,
        "confidence": round(adjusted_confidence, 3),
        "summary": summary,
        "evidence": evidence,
        "needs_review": needs_review,
        "reasoning": reasoning
    }


def analyze_risks(rag_results: Dict[str, Any]) -> Dict[str, Any]:
    risks = []
    errors = []
    for risk_type, rag_items in rag_results.items():
        try:
            risk = assess_risk(risk_type, rag_items)
            if risk:
                risks.append(risk)
            else:
                errors.append(f"Insufficient evidence for {risk_type} risk")
        except Exception as e:
            errors.append(f"Error assessing {risk_type} risk: {str(e)}")
    return {"risks": risks, "errors": errors}


def generate_memo_text(
    ticker: str, 
    analysis_date: str, 
    run_id: str, 
    risks: List[Dict[str, Any]],
    market_data: Dict[str, Any] = None,
    news_data: List[Dict[str, Any]] = None,
    policy_result: Dict[str, Any] = None,
    composite_score: float = None
) -> str:
    total_risks = len(risks)
    high_severity = sum(1 for r in risks if r["severity"] in ["high", "critical"])
    needs_review = sum(1 for r in risks if r.get("needs_review", False))
    
    score_display = f"Composite Risk Score: **{composite_score:.2f}**" if composite_score is not None else ""
    
    # LLM Executive Summary
    risk_summaries = "\n".join([f"- {r['risk_type']} ({r['severity']}): {r['summary']}" for r in risks])
    exec_prompt = f"""Generate a 2-paragraph professional executive summary for a risk analysis report on {ticker}.
Risk Findings:
{risk_summaries}

Market Factors:
{json.dumps(market_data or {}, indent=2)}

Include the composite score ({composite_score}) in your narrative. Focus on the most critical threats."""
    
    llm_result = llm_analyze(exec_prompt, "You are a senior financial analyst writing for a board of directors. Be formal and insightful.")
    exec_summary = llm_result.get("content", "")
    if not exec_summary:
        exec_summary = f"This report identifies **{total_risks} risk areas** based on analysis of SEC filings and market data. High/Critical Severity: {high_severity} risks. Flagged for Review: {needs_review} risks."

    memo = f"""# Financial Risk Analysis Report

**Ticker:** {ticker}  
**Analysis Date:** {analysis_date}  
**Run ID:** `{run_id}`

---

## Executive Summary

{score_display}

{exec_summary}

"""
    if market_data:
        mcap = market_data.get('marketCap')
        mcap_str = f"{mcap:,}" if isinstance(mcap, (int, float)) else "N/A"
        
        memo +=f"""### Market Summary
- **Current Price:** {market_data.get('currentPrice', 'N/A')} {market_data.get('currency', 'USD')}
- **Market Cap:** {mcap_str}
- **Trailing P/E:** {market_data.get('trailingPE', 'N/A')}
- **Beta:** {market_data.get('beta', 'N/A')}

"""

    if policy_result:
        status = "✅ COMPLIANT" if policy_result.get("is_compliant") else "❌ NON-COMPLIANT"
        memo += f"### Policy Compliance: {status}\n"
        for violation in policy_result.get("violations", []):
            memo += f"- **{violation['policy']}**: {violation['message']}\n"
        for rec in policy_result.get("recommendations", []):
            memo += f"- *Recommendation*: {rec}\n"
        memo += "\n"

    if news_data:
        memo += "### Recent News\n"
        for item in news_data[:3]:
            memo += f"- **{item['title']}** ({item['publisher']}, {item['date']})\n"
        memo += "\n"

    memo += "---\n\n## Risk Assessment\n\n"
    severity_order = ["critical", "high", "medium", "low"]
    risks_by_severity = {s: [] for s in severity_order}
    for risk in risks:
        risks_by_severity[risk["severity"]].append(risk)
    
    for severity in severity_order:
        severity_risks = risks_by_severity[severity]
        if not severity_risks: continue
        memo += f"### {severity.upper()} Severity Risks\n\n"
        for risk in severity_risks:
            memo += f"#### {risk['risk_type'].title()} Risk\n\n"
            memo += f"**Confidence:** {risk['confidence']:.1%}"
            if risk.get("needs_review"): memo += " ⚠️ **NEEDS REVIEW**"
            memo += f"\n\n**Summary:** {risk['summary']}\n\n"
            memo += f"**Analysis:** {risk['reasoning']}\n\n"
            if risk.get("evidence"):
                memo += "**Evidence:**\n\n"
                for i, ev in enumerate(risk["evidence"][:5], 1):
                    memo += f"{i}. `[{ev['chunk_id']}]` (relevance: {ev['relevance_score']:.2f})\n"
                    memo += f"   > {ev['excerpt'][:200].strip()}...\n\n"
            memo += "---\n\n"
            
    memo += f"""## Methodology

### Data Sources
- SEC EDGAR filings (10-K, 10-Q)
- Vector search over chunked filing text

### Risk Categories
1. **Liquidity Risk**: Cash flow, working capital, debt obligations
2. **Legal Risk**: Litigation, regulatory issues, compliance
3. **Guidance Risk**: Forward-looking statements, projections
4. **Operations Risk**: Business disruptions, supply chain
5. **Concentration Risk**: Customer/supplier/geographic concentration

### Quality Gate
- Minimum 2 evidence chunks required per risk
- Risks with insufficient evidence are flagged for manual review
- Confidence scores reduced by 50% when evidence is weak

### Citation Format
- All claims cite specific chunk IDs: `[chunk_abc123]`
- Relevance scores indicate search quality (0.0 - 1.0)
- Excerpts provided for verification

---

## Audit Trail

**Run ID:** `{run_id}`  
**Generated:** {datetime.utcnow().isoformat()}Z

All agent actions logged in MCP audit database.

"""
    return memo


def synthesize_risk_data(
    ticker: str, 
    analysis_date: str, 
    run_id: str, 
    risks: List[Dict[str, Any]], 
    tool_calls: List[Dict[str, Any]] = None,
    market_data: Dict[str, Any] = None,
    news_data: List[Dict[str, Any]] = None,
    policy_result: Dict[str, Any] = None,
    composite_score: float = None
) -> Dict[str, Any]:
    tool_summary = {}
    for tc in (tool_calls or []):
        tool = tc["tool"]
        if tool not in tool_summary: tool_summary[tool] = {"count": 0, "total_latency": 0}
        tool_summary[tool]["count"] += 1
        tool_summary[tool]["total_latency"] += tc.get("latency_ms", 0)
    
    tool_calls_json = [
        {"tool": t, "count": s["count"], "avg_latency_ms": s["total_latency"]/s["count"] if s["count"] > 0 else 0}
        for t, s in tool_summary.items()
    ]
    
    memo = generate_memo_text(
        ticker, analysis_date, run_id, risks, 
        market_data=market_data, 
        news_data=news_data,
        policy_result=policy_result,
        composite_score=composite_score
    )
    
    packet = {
        "run_id": run_id,
        "ticker": ticker,
        "analysis_date": analysis_date,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "composite_score": composite_score,
        "market_data": market_data,
        "policy_result": policy_result,
        "risks": risks,
        "metadata": {
            "total_risks": len(risks),
            "high_severity_count": sum(1 for r in risks if r["severity"] in ["high", "critical"]),
            "needs_review_count": sum(1 for r in risks if r.get("needs_review", False)),
            "risk_types_analyzed": list(set(r["risk_type"] for r in risks))
        },
        "tool_call_summaries": tool_calls_json,
        "notes": f"Analysis completed with {len(risks)} risks identified"
    }
    return {"memo_content": memo, "risk_packet": packet}
