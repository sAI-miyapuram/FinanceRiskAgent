"""
Research Node - Executes multi-modal retrieval via MCP.
This node orchestrated parallel searches across SEC RAG, Market Data, and Financial News.
"""

import asyncio
import httpx
from typing import Dict, Any
from ..state import AgentState


# Predefined risk queries
RISK_QUERIES = {
    "liquidity": "cash flow liquidity working capital current ratio debt obligations credit facility covenant compliance cash position",
    "legal": "litigation legal proceedings regulatory investigation SEC enforcement lawsuit settlement contingent liability legal risk",
    "guidance": "forward-looking statements outlook guidance projections risk factors cautionary statements uncertainty",
    "operations": "operations disruption supply chain key personnel management changes business interruption operational challenges",
    "concentration": "customer concentration supplier concentration geographic concentration revenue concentration dependency single customer"
}


async def mcp_call(client: httpx.AsyncClient, mcp_url: str, run_id: str, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """Call MCP tool via a shared HTTP client."""
    r = await client.post(
        f"{mcp_url}/call",
        json={"run_id": run_id, "tool": tool, "args": args}
    )
    r.raise_for_status()
    return r.json()


async def research_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute parallel RAG searches, market data fetch, and news retrieval via MCP.
    
    Args:
        state (AgentState): The current graph state containing ticker and MCP configuration.
        
    Returns:
        Dict[str, Any]: Updated state keys including rag_results, market_data, and news_data.
    """
    ticker = state["ticker"]
    run_id = state["run_id"]
    mcp_url = state["mcp_url"]
    
    rag_results = {}
    market_data = {}
    news_data = []
    tool_calls = []
    errors = []
    
    async with httpx.AsyncClient(timeout=600) as client:
        # 1. Fetch Market Data
        try:
            m_resp = await mcp_call(client, mcp_url, run_id, "market.get_ticker_info", {"ticker": ticker})
            tool_calls.append({"tool": "market.get_ticker_info", "latency_ms": m_resp.get("latency_ms", 0)})
            if m_resp["ok"]:
                market_data = m_resp["result"]
            else:
                errors.append(f"Market data fetch failed: {m_resp.get('error')}")
        except Exception as e:
            errors.append(f"Market data exception: {str(e)}")

        # 2. Fetch News Data
        try:
            n_resp = await mcp_call(client, mcp_url, run_id, "news.get_ticker_news", {"ticker": ticker, "limit": 5})
            tool_calls.append({"tool": "news.get_ticker_news", "latency_ms": n_resp.get("latency_ms", 0)})
            if n_resp["ok"]:
                news_data = n_resp["result"].get("news", [])
            else:
                errors.append(f"News fetch failed: {n_resp.get('error')}")
        except Exception as e:
            errors.append(f"News exception: {str(e)}")

        # 3. Execute RAG search for each risk type in parallel
        risk_types = list(RISK_QUERIES.keys())
        tasks = []
        
        for risk_type in risk_types:
            query = RISK_QUERIES[risk_type]
            tasks.append(mcp_call(
                client=client,
                mcp_url=mcp_url,
                run_id=run_id,
                tool="rag.search",
                args={
                    "query": query,
                    "ticker": ticker,
                    "top_k": 8,
                    "search_mode": "hybrid"
                }
            ))
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, response in enumerate(responses):
            risk_type = risk_types[i]
            if isinstance(response, Exception):
                errors.append(f"Exception in RAG search for {risk_type}: {str(response)}")
                rag_results[risk_type] = []
                continue
                
            tool_calls.append({
                "tool": "rag.search",
                "risk_type": risk_type,
                "latency_ms": response.get("latency_ms", 0)
            })
            
            if response.get("ok"):
                rag_results[risk_type] = response["result"]["items"]
            else:
                errors.append(f"RAG search failed for {risk_type}: {response.get('error')}")
                rag_results[risk_type] = []
    
    return {
        "rag_results": rag_results,
        "market_data": market_data,
        "news_data": news_data,
        "tool_calls": tool_calls,
        "errors": errors,
        "status": "research_complete"
    }
