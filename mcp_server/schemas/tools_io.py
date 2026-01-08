from pydantic import BaseModel, Field
from typing import Any, Dict, Optional, List

class ToolSpec(BaseModel):
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]

class ToolCallRequest(BaseModel):
    run_id: str = Field(..., description="Correlation ID for a single end-to-end run")
    tool: str = Field(..., description="Tool name")
    args: Dict[str, Any] = Field(default_factory=dict)

class ToolCallResponse(BaseModel):
    run_id: str
    tool: str
    ok: bool
    result: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    latency_ms: int
