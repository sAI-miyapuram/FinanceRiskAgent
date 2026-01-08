"""Agent state schema for risk analysis workflow."""

from typing import TypedDict, List, Dict, Any, Annotated
from operator import add


class AgentState(TypedDict):
    """State for the risk analysis agent workflow."""
    
    # Input
    ticker: str
    run_id: str
    analysis_date: str
    
    # MCP connection
    mcp_url: str
    
    # Research phase
    filings_found: List[Dict[str, Any]]
    chunks_indexed: int
    
    # Analysis phase
    risk_queries: List[Dict[str, str]]  # {risk_type, query}
    rag_results: Dict[str, List[Dict[str, Any]]]  # risk_type -> search results
    market_data: Dict[str, Any]
    news_data: List[Dict[str, Any]]
    
    # Risk assessment
    risks: Annotated[List[Dict[str, Any]], add]  # Accumulate risks
    policy_result: Dict[str, Any]
    composite_score: float
    
    # Output
    risk_packet: Dict[str, Any]
    memo_content: str
    
    # Metadata
    tool_calls: Annotated[List[Dict[str, Any]], add]  # Accumulate tool calls
    errors: Annotated[List[str], add]  # Accumulate errors
    status: str  # current, completed, failed
