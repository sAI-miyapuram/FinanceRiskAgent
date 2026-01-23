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


async def synthesize_node(state: AgentState) -> Dict[str, Any]:
    """
    Finalize the agentic workflow by consolidating all analysis into a 
    professional board-level risk memo and structured data packet.
    
    Args:
        state (AgentState): The current graph state containing all upstream results.
        
    Returns:
        Dict[str, Any]: Final report content and status.
    """
    mcp_url = state["mcp_url"]
    run_id = state["run_id"]
    
    response = await mcp_call(
        mcp_url=mcp_url,
        run_id=run_id,
        tool="risk.synthesize",
        args={
            "ticker": state["ticker"],
            "analysis_date": state["analysis_date"],
            "run_id": run_id,
            "risks": state["risks"],
            "tool_calls": state.get("tool_calls", []),
            "market_data": state.get("market_data"),
            "news_data": state.get("news_data"),
            "policy_result": state.get("policy_result"),
            "composite_score": state.get("composite_score")
        }
    )
    
    if not response["ok"]:
        return {"errors": [f"Synthesis tool failed: {response.get('error')}"], "status": "failed"}
    
    result = response["result"]
    risk_packet = result["risk_packet"]
    
    # Save to disk
    import json
    import os
    from pathlib import Path
    
    output_dir = Path("./outputs")
    output_dir.mkdir(exist_ok=True)
    
    ticker = state["ticker"]
    run_id = state["run_id"]
    filename = output_dir / f"{ticker}_{run_id}_risk_packet.json"
    
    with open(filename, "w") as f:
        json.dump(risk_packet, f, indent=2)
        
    return {
        "memo_content": result["memo_content"],
        "risk_packet": risk_packet,
        "tool_calls": [{"tool": "risk.synthesize", "latency_ms": response.get("latency_ms", 0)}],
        "status": "synthesis_complete"
    }
