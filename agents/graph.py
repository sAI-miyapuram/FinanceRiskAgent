"""Agent graph orchestration using LangGraph."""

from langgraph.graph import StateGraph, END
from .state import AgentState
from .nodes.ingestion import ingestion_node
from .nodes.research import research_node
from .nodes.analyze import analyze_node
from .nodes.synthesize import synthesize_node


def create_agent_graph():
    """
    Create the risk analysis agent workflow graph.
    
    Workflow:
    1. Ingestion: Check and ingest SEC filings if needed
    2. Research: Execute RAG queries via MCP
    3. Analyze: Build risk assessments with quality gate
    4. Synthesize: Generate memo and risk packet
    """
    
    # Create graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("ingestion", ingestion_node)
    workflow.add_node("research", research_node)
    workflow.add_node("analyze", analyze_node)
    workflow.add_node("synthesize", synthesize_node)
    
    # Define edges (linear workflow with ingestion first)
    workflow.set_entry_point("ingestion")
    workflow.add_edge("ingestion", "research")
    workflow.add_edge("research", "analyze")
    workflow.add_edge("analyze", "synthesize")
    workflow.add_edge("synthesize", END)
    
    # Compile graph
    return workflow.compile()


# Export compiled graph
agent_graph = create_agent_graph()
