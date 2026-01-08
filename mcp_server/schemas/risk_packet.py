"""Strict Pydantic schemas for risk packet and evidence structures."""

from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class RiskEvidence(BaseModel):
    """Evidence for a risk item, based on chunk IDs from vector store."""
    
    chunk_id: str = Field(..., description="Unique chunk identifier from vector store")
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="Relevance score from RAG search")
    excerpt: str = Field(..., max_length=500, description="Brief excerpt from the chunk (max 500 chars)")
    
    class Config:
        frozen = True


class RiskItem(BaseModel):
    """Individual risk assessment item with evidence chain."""
    
    risk_type: Literal["liquidity", "legal", "guidance", "operations", "concentration"] = Field(
        ..., description="Category of financial risk"
    )
    severity: Literal["low", "medium", "high", "critical"] = Field(
        ..., description="Risk severity level"
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, 
        description="Confidence score (0-1), reduced by quality gate if evidence is weak"
    )
    summary: str = Field(..., min_length=10, max_length=500, description="Brief risk summary")
    evidence: List[RiskEvidence] = Field(
        default_factory=list, 
        description="List of evidence items supporting this risk"
    )
    needs_review: bool = Field(
        default=False, 
        description="Quality gate flag: True if evidence is insufficient"
    )
    reasoning: str = Field(..., min_length=20, description="Detailed reasoning for this risk assessment")
    
    class Config:
        frozen = True


class ToolCallSummary(BaseModel):
    """Summary of tool call statistics."""
    
    tool: str
    count: int
    avg_latency_ms: float


class RiskPacket(BaseModel):
    """Complete risk assessment output for a ticker."""
    
    run_id: str = Field(..., description="Unique run identifier for audit trail")
    ticker: str = Field(..., min_length=1, max_length=10, description="Stock ticker symbol")
    analysis_date: str = Field(..., description="ISO date of analysis (YYYY-MM-DD)")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    risks: List[RiskItem] = Field(..., min_items=1, description="List of identified risks")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Additional metadata (filings analyzed, date ranges, etc.)"
    )
    tool_call_summaries: List[ToolCallSummary] = Field(
        default_factory=list,
        description="Summary of MCP tool calls made during analysis"
    )
    notes: Optional[str] = None
    
    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, v: str) -> str:
        """Normalize ticker to uppercase."""
        return v.strip().upper()
    
    class Config:
        frozen = True


class MemoMetadata(BaseModel):
    """Metadata for risk memo generation."""
    
    ticker: str
    analysis_date: str
    run_id: str
    total_risks: int
    high_severity_count: int
    needs_review_count: int
    filings_analyzed: List[str] = Field(default_factory=list)
    
    class Config:
        frozen = True
