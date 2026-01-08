import time
import os
import inspect
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .db import SessionLocal, init_db
from .schemas.tools_io import ToolSpec, ToolCallRequest, ToolCallResponse
from .tools.audit import record_tool_call
from .tools import memory as mem
from .tools import sec as sec_tools
from .tools import rag as rag_tools
from .tools import risk as risk_tools
from .tools import market as market_tools
from .tools import news as news_tools
from .tools import policy as policy_tools
from .tools import signals as signals_tools
from .tools import vision as vision_tools
from .config import settings

# Import routers
from .api import chat as chat_api

app = FastAPI(
    title="Finance Risk Review Agent - MCP Server",
    version="1.0.0",
    description="MCP control plane for auditable finance risk analysis"
)

# Register routers
app.include_router(chat_api.router, prefix="/api", tags=["chat"])

# CORS middleware for potential frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.on_event("startup")
def _startup():
    """Initialize database and create output directories."""
    init_db()
    
    # Create output directories
    os.makedirs(settings.output_dir, exist_ok=True)
    os.makedirs(settings.data_raw_dir, exist_ok=True)
    os.makedirs(settings.data_parsed_dir, exist_ok=True)
    os.makedirs(os.path.dirname(settings.chroma_path), exist_ok=True)
    
    print("\n" + "="*60)
    print("Finance Risk Review Agent - MCP Server")
    print("="*60)
    print(f"Database: {settings.database_url}")
    print(f"Vector Store: {settings.chroma_path}")
    print(f"Output Directory: {settings.output_dir}")
    print(f"MCP Tools: 6 available")
    print("="*60 + "\n")


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "mcp-server",
        "version": "1.0.0",
        "timestamp": time.time()
    }

TOOLS: dict[str, ToolSpec] = {
    "memory.put": ToolSpec(
        name="memory.put",
        description="Store a memory item in a namespace.",
        input_schema={
            "type": "object",
            "properties": {
                "namespace": {"type": "string"},
                "key": {"type": "string"},
                "value": {"type": "string"},
                "ttl_seconds": {"type": ["integer", "null"]},
                "provenance": {"type": ["object", "null"]},
            },
            "required": ["namespace", "key", "value"],
        },
        output_schema={"type": "object"},
    ),
    "memory.search": ToolSpec(
        name="memory.search",
        description="Search memory items by substring match (MVP).",
        input_schema={
            "type": "object",
            "properties": {
                "namespace": {"type": "string"},
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["namespace", "query"],
        },
        output_schema={"type": "object"},
    ),
    "sec.search_filings": ToolSpec(
        name="sec.search_filings",
        description="Search recent SEC filings for a ticker within a date range.",
        input_schema={
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "form_types": {"type": "array", "items": {"type": "string"}},
                "start_date": {"type": "string"},
                "end_date": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["ticker", "form_types", "start_date", "end_date"],
        },
        output_schema={"type": "object"},
    ),
    "sec.get_filing_html": ToolSpec(
        name="sec.get_filing_html",
        description="Fetch SEC filing HTML by doc_id returned from sec.search_filings.",
        input_schema={
            "type": "object",
            "properties": {"doc_id": {"type": "string"}},
            "required": ["doc_id"],
        },
        output_schema={"type": "object"},
    ),
    "rag.upsert_chunks": ToolSpec(
        name="rag.upsert_chunks",
        description="Upsert parsed chunks into vector index.",
        input_schema={
            "type": "object",
            "properties": {"chunks": {"type": "array", "items": {"type": "object"}}},
            "required": ["chunks"],
        },
        output_schema={"type": "object"},
    ),
    "rag.search": ToolSpec(
        name="rag.search",
        description="Vector search over chunks.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "ticker": {"type": ["string", "null"]},
                "top_k": {"type": "integer", "default": 8},
            },
            "required": ["query"],
        },
        output_schema={"type": "object"},
    ),
    "risk.analyze": ToolSpec(
        name="risk.analyze",
        description="Analyze RAG results and build risk assessments with quality gate.",
        input_schema={
            "type": "object",
            "properties": {
                "rag_results": {"type": "object"},
            },
            "required": ["rag_results"],
        },
        output_schema={"type": "object"},
    ),
    "risk.synthesize": ToolSpec(
        name="risk.synthesize",
        description="Generate risk memo and risk packet from assessments.",
        input_schema={
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "analysis_date": {"type": "string"},
                "run_id": {"type": "string"},
                "risks": {"type": "array", "items": {"type": "object"}},
                "tool_calls": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["ticker", "analysis_date", "run_id", "risks"],
        },
        output_schema={"type": "object"},
    ),
    "market.get_ticker_info": ToolSpec(
        name="market.get_ticker_info",
        description="Get basic info and key statistics for a ticker.",
        input_schema={
            "type": "object",
            "properties": {"ticker": {"type": "string"}},
            "required": ["ticker"],
        },
        output_schema={"type": "object"},
    ),
    "market.get_price_history": ToolSpec(
        name="market.get_price_history",
        description="Get historical price data for a ticker.",
        input_schema={
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "period": {"type": "string", "default": "3mo"},
            },
            "required": ["ticker"],
        },
        output_schema={"type": "object"},
    ),
    "news.get_ticker_news": ToolSpec(
        name="news.get_ticker_news",
        description="Get recent news for a specific ticker.",
        input_schema={
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "limit": {"type": "integer", "default": 5},
            },
            "required": ["ticker"],
        },
        output_schema={"type": "object"},
    ),
    "policy.check_compliance": ToolSpec(
        name="policy.check_compliance",
        description="Check a list of risks and market data against defined policies.",
        input_schema={
            "type": "object",
            "properties": {
                "risks": {"type": "array", "items": {"type": "object"}},
                "market_data": {"type": ["object", "null"]},
            },
            "required": ["risks"],
        },
        output_schema={"type": "object"},
    ),
    "signals.calculate_score": ToolSpec(
        name="signals.calculate_score",
        description="Calculate a composite risk score (0-100) based on all available data.",
        input_schema={
            "type": "object",
            "properties": {
                "risks": {"type": "array", "items": {"type": "object"}},
                "market_data": {"type": ["object", "null"]},
            },
            "required": ["risks"],
        },
        output_schema={"type": "object"},
    ),
}

@app.get("/tools", response_model=list[ToolSpec])
def list_tools():
    return list(TOOLS.values())

@app.post("/call", response_model=ToolCallResponse)
async def call_tool(req: ToolCallRequest, db: Session = Depends(get_db)):
    """
    Unified entry point for calling MCP tools.
    Dispatches to the appropriate tool implementation based on the request.
    """
    started = time.time()
    tool_name = req.tool
    args = req.args or {}

    # Define tool dispatch map
    # Some tools are async, some are sync. We handle both.
    TOOL_DISPATCH = {
        "memory.put": lambda: mem.memory_put(
            db=db,
            namespace=args.get("namespace"),
            key=args.get("key"),
            value=args.get("value"),
            ttl_seconds=args.get("ttl_seconds"),
            provenance=args.get("provenance"),
        ),
        "memory.search": lambda: mem.memory_search(
            db=db,
            namespace=args.get("namespace"),
            query=args.get("query"),
            limit=int(args.get("limit", 10)),
        ),
        "sec.search_filings": lambda: sec_tools.sec_search_filings(
            ticker=args.get("ticker"),
            form_types=args.get("form_types"),
            start_date=args.get("start_date"),
            end_date=args.get("end_date"),
            limit=int(args.get("limit", 10)),
        ),
        "sec.get_filing_html": lambda: sec_tools.sec_get_filing_html(
            doc_id=args.get("doc_id")
        ),
        "rag.upsert_chunks": lambda: rag_tools.rag_upsert_chunks(
            args.get("chunks", [])
        ),
        "rag.search": lambda: rag_tools.rag_search(
            query=args.get("query"),
            ticker=args.get("ticker"),
            top_k=int(args.get("top_k", 8)),
        ),
        "risk.analyze": lambda: risk_tools.analyze_risks(
            rag_results=args.get("rag_results", {})
        ),
        "risk.synthesize": lambda: risk_tools.synthesize_risk_data(
            ticker=args.get("ticker"),
            analysis_date=args.get("analysis_date"),
            run_id=args.get("run_id"),
            risks=args.get("risks", []),
            tool_calls=args.get("tool_calls", []),
            market_data=args.get("market_data"),
            news_data=args.get("news_data"),
            policy_result=args.get("policy_result"),
            composite_score=args.get("composite_score")
        ),
        "market.get_ticker_info": lambda: market_tools.get_ticker_info(
            ticker=args.get("ticker")
        ),
        "market.get_price_history": lambda: market_tools.get_price_history(
            ticker=args.get("ticker"),
            period=args.get("period", "3mo")
        ),
        "news.get_ticker_news": lambda: news_tools.get_ticker_news(
            ticker=args.get("ticker"),
            limit=int(args.get("limit", 5))
        ),
        "policy.check_compliance": lambda: policy_tools.check_policy_compliance(
            risks=args.get("risks", []),
            market_data=args.get("market_data")
        ),
        "signals.calculate_score": lambda: signals_tools.calculate_composite_score(
            risks=args.get("risks", []),
            market_data=args.get("market_data")
        ),
        "vision.analyze_document": lambda: vision_tools.analyze_document(
            image_base64=args.get("image_base64"),
            prompt=args.get("prompt"),
            model=args.get("model", "llama3.2-vision")
        ),
    }

    ok = True
    error = None
    result = {}

    try:
        if tool_name in TOOL_DISPATCH:
            executor = TOOL_DISPATCH[tool_name]
            # Check if the tool implementation is a coroutine
            
            # Since we wrapped in lambda, we need to call it and see if it's awaitable
            # or use a more robust registry. For now, let's keep it simple:
            # Most tools in this project are either async or return results directly.
            
            # Special handling for async tools
            is_async = tool_name in ["sec.search_filings", "sec.get_filing_html", "vision.analyze_document"]
            
            if is_async:
                result = await executor()
            else:
                result = executor()
        else:
            ok = False
            error = f"Unknown tool: {tool_name}"
    except Exception as e:
        import traceback
        ok = False
        error = f"{type(e).__name__}: {str(e)}"
        print(f"Error calling tool {tool_name}: {error}")
        traceback.print_exc()

    # Log tool call for auditability
    latency_ms = record_tool_call(
        db=db,
        run_id=req.run_id,
        tool_name=tool_name,
        started=started,
        request_json={"tool": tool_name, "args": args},
        ok=ok,
        response_json=result if ok else {},
        error=error,
    )

    return ToolCallResponse(
        run_id=req.run_id,
        tool=tool_name,
        ok=ok,
        result=result if ok else {},
        error=error,
        latency_ms=latency_ms,
    )
