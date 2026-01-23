import httpx
from typing import Dict, Any
from ..state import AgentState


async def mcp_call(mcp_url: str, run_id: str, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """Call MCP tool via HTTP."""
    async with httpx.AsyncClient(timeout=600) as client:
        r = await client.post(
            f"{mcp_url}/call",
            json={"run_id": run_id, "tool": tool, "args": args}
        )
        r.raise_for_status()
        return r.json()


async def analyze_node(state: AgentState) -> Dict[str, Any]:
    """
    Orchestrate multi-step analysis including risk identification, policy compliance,
    and composite scoring.
    
    Args:
        state (AgentState): The current graph state containing research results.
        
    Returns:
        Dict[str, Any]: Analysis results including identified risks and scores.
    """
    mcp_url = state["mcp_url"]
    run_id = state["run_id"]
    rag_results = state.get("rag_results", {})
    market_data = state.get("market_data", {})
    
    # 1. Primary Risk Analysis
    r_resp = await mcp_call(
        mcp_url=mcp_url,
        run_id=run_id,
        tool="risk.analyze",
        args={"rag_results": rag_results}
    )
    
    if not r_resp["ok"]:
        return {"errors": [f"Analysis tool failed: {r_resp.get('error')}"], "status": "failed"}
    
    risks = r_resp["result"]["risks"]
    tool_calls = [{"tool": "risk.analyze", "latency_ms": r_resp.get("latency_ms", 0)}]

    # 2. Policy Compliance Check
    policy_result = {}
    try:
        p_resp = await mcp_call(
            mcp_url=mcp_url,
            run_id=run_id,
            tool="policy.check_compliance",
            args={"risks": risks, "market_data": market_data}
        )
        tool_calls.append({"tool": "policy.check_compliance", "latency_ms": p_resp.get("latency_ms", 0)})
        if p_resp["ok"]:
            policy_result = p_resp["result"]
    except Exception:
        pass

    # 3. Composite Risk Scoring
    composite_score = 0
    try:
        s_resp = await mcp_call(
            mcp_url=mcp_url,
            run_id=run_id,
            tool="signals.calculate_score",
            args={"risks": risks, "market_data": market_data}
        )
        tool_calls.append({"tool": "signals.calculate_score", "latency_ms": s_resp.get("latency_ms", 0)})
        if s_resp["ok"]:
            composite_score = s_resp["result"].get("composite_score", 0)
    except Exception:
        pass
    
    return {
        "risks": risks,
        "policy_result": policy_result,
        "composite_score": composite_score,
        "tool_calls": tool_calls,
        "status": "analysis_complete"
    }
