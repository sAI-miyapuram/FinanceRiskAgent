# Finance Risk Review Agent - Comprehensive Documentation

## 1) Overview
The Finance Risk Review Agent is an MCP-first, LangGraph-orchestrated system that analyzes SEC filings for financial risks, produces evidence-backed risk assessments, and generates board-ready memos. It combines a Streamlit user interface, a FastAPI-based MCP server for auditable tool calls, and a hybrid RAG pipeline (vector + keyword + reranking) to ground outputs in source filings.

## 2) System Goals
- Deliver explainable risk analysis with chunk-level citations from SEC filings.
- Provide a unified, auditable control plane for all model/tool actions (MCP).
- Support both interactive chat and batch-style risk memo generation.
- Enable local-first inference with optional fine-tuning workflows.

---

## 3) High-Level Architecture
The system is organized into four primary layers: UI, Orchestration, MCP Tools, and Data/Models.

```mermaid
graph LR
    User((User)) --> UI[Streamlit UI]
    UI -->|ticker/query| Orchestration[LangGraph Agent]
    Orchestration -->|tool calls| MCP[MCP Server / FastAPI]
    MCP --> Tools[MCP Tools]
    Tools --> Data[SEC filings / Market data / News / RAG]
    Tools --> Models[LLM Providers]
    Data --> MCP
    Models --> MCP
    MCP --> Orchestration
    Orchestration --> UI
```

**Primary Components**
- **Streamlit UI**: Interactive dashboard for risk analysis, charts, and chat.
- **LangGraph Agent**: Structured workflow with ingestion → research → analysis → synthesis.
- **MCP Server**: FastAPI service that registers tools and logs all tool calls.
- **RAG Pipeline**: Hybrid retrieval using vector search, BM25, and cross-encoder reranking.
- **LLM Providers**: Local Ollama or fine-tuned transformer models for analysis and synthesis.
- **Audit Store**: SQLite database for tool call traceability.

---

## 4) Data Flow Diagram (DFD)

```mermaid
flowchart TD
    User((User)) --> UI[Streamlit UI]
    UI -->|ticker selection| Ingestion[Ingestion Node]
    UI -->|chat query| Chat[Chat Agent]

    Ingestion -->|sec.search_filings + sec.get_filing_html| SEC[SEC EDGAR]
    Ingestion -->|rag.upsert_chunks| VectorDB[(ChromaDB)]

    Research[Research Node] -->|rag.search| VectorDB
    Research -->|hybrid retrieval + reranking| Evidence[Top Evidence Chunks]

    Analyze[Analysis Node] -->|risk.analyze + policy.check + signals.scoring| LLM[LLM Providers]
    Analyze -->|market/news tools| ExtData[Market/News APIs]

    Synthesize[Synthesis Node] -->|risk.synthesize| Memo[Risk Memo]

    Chat -->|rag.search + memory| VectorDB
    Chat --> LLM

    Memo --> UI
    LLM --> UI

    MCP[MCP Server] -. audit .-> AuditDB[(mcp.db)]
    Ingestion --> MCP
    Research --> MCP
    Analyze --> MCP
    Synthesize --> MCP
    Chat --> MCP
```

---

## 5) Low-Level Architecture

### 5.1 Streamlit UI (`streamlit_app.py`)
- **User Inputs**: Ticker symbol, chat prompts, analysis triggers.
- **Outputs**: Risk summaries, charts, and PDF-ready memo.
- **Market Data**: Uses `yfinance` for price history and key stats.

### 5.2 LangGraph Workflow (`agents/`)
- **`agents/graph.py`** defines the pipeline and execution order:
  1. **Ingestion Node**: Downloads SEC filings (if needed), parses and stores chunks.
  2. **Research Node**: Queries RAG for each risk dimension.
  3. **Analyze Node**: Calls MCP risk tools + policy/signals for scoring.
  4. **Synthesize Node**: Builds the final memo with summaries and evidence.

### 5.3 MCP Server (`mcp_server/`)
- **`app.py`** registers tools, exposes `/tool_call` endpoints, and logs tool usage.
- **Audit Logging**: Every tool call is persisted to `mcp.db` for traceability.
- **Tool Categories**:
  - **SEC**: Search and fetch filings.
  - **RAG**: Upsert and search chunk embeddings.
  - **Risk**: Analyze and synthesize risk profiles.
  - **Market/News**: Pull external context for the ticker.
  - **Policy/Signals/Vision**: Domain-specific analysis helpers.
  - **Memory**: Persistent chat memory retrieval.

### 5.4 RAG Pipeline (`mcp_server/rag/`)
- **Embeddings**: all-MiniLM-L6-v2 for vector indexing.
- **Hybrid Search**: Vector similarity + BM25 keyword matching.
- **Reranking**: Cross-encoder filters top evidence chunks.

### 5.5 LLM Layer (`mcp_server/llm/`)
- **Providers**: Local Ollama and optional fine-tuned transformer models.
- **Fallback Chain**: Lightweight model for speed → specialized model for quality.

### 5.6 Persistence
- **SQLite**: `mcp.db` stores tool calls and audit trails.
- **Vector Store**: ChromaDB for chunk embeddings.
- **File Outputs**: Risk memos and artifacts saved to `output/`.

---

## 6) Functional Workflows

### 6.1 Risk Analysis Workflow
1. **Ingestion**: Fetch SEC filings for ticker, parse, chunk, and embed.
2. **Research**: Run hybrid RAG searches for risk categories.
3. **Analysis**: Score risks using LLM prompts + policy checks + signals.
4. **Synthesis**: Generate board-ready memo with evidence citations.

### 6.2 Interactive Chat Workflow
1. User submits a question in Streamlit chat.
2. Chat agent queries memory + RAG for context.
3. LLM generates a grounded response with citations.

### 6.3 Auditability Workflow
1. Every tool call passes through MCP.
2. Tool call inputs, outputs, timestamps stored in `mcp.db`.
3. Audit logs are queryable for compliance.

---

## 7) Technical Details

### 7.1 Risk Scoring Logic
- **Severity Mapping** from 1-10 threat score to LOW/MEDIUM/HIGH/CRITICAL.
- **Calibration Guards** enforce higher severity when keywords indicate major risk.
- **Quality Gate** reduces confidence when evidence is insufficient.

### 7.2 Tool Call Protocol
- Tools are exposed via HTTP/JSON-RPC with strict schemas.
- MCP ensures unified access control and audit logging.

### 7.3 External Integrations
- **SEC EDGAR**: Filing retrieval.
- **yfinance**: Market pricing and statistics.
- **News APIs**: Supplemental signals and headlines.

---

## 8) High-Level Deployment Flow

```mermaid
sequenceDiagram
    participant User
    participant UI as Streamlit UI
    participant Agent as LangGraph Agent
    participant MCP as MCP Server
    participant Tools as Tool Modules
    participant DB as mcp.db

    User->>UI: Select ticker / Ask question
    UI->>Agent: Request analysis
    Agent->>MCP: Tool call (risk, rag, sec)
    MCP->>Tools: Execute tool
    Tools-->>MCP: Return results
    MCP->>DB: Audit log
    MCP-->>Agent: Tool response
    Agent-->>UI: Memo / response
    UI-->>User: Display output
```

---

## 9) Operations & Extensibility

### Add a New Tool
1. Create a function in `mcp_server/tools/`.
2. Register it in `mcp_server/app.py`.
3. Update any agent node prompts if needed.

### Run the Platform
- **MCP Server + UI**: `python scripts/start_app.py`
- **E2E Tests**: `python scripts/test_e2e.py`
- **Model Evaluation**: `python scripts/evaluate_risk.py`

---

## 10) Glossary
- **MCP**: Model Context Protocol; unifies tool calls and audit logging.
- **RAG**: Retrieval-Augmented Generation; uses external evidence in prompts.
- **LangGraph**: Graph-based orchestration for multi-step LLM workflows.
- **ChromaDB**: Vector database storing embedding chunks.
