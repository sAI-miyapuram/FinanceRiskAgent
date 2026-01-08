# 💼 Finance Risk Review Agent: Technical implementation & Architecture

## 1. System Architecture: The "MCP-First" Paradigm

The platform is built on the **Model Context Protocol (MCP)**, which decouples the high-level reasoning (the Agent) from low-level capabilities (the Tools). This ensures that every action taken by the AI is deterministic, auditable, and restricted.

### 🏗️ Detailed Architecture Diagram

```mermaid
graph TD
    subgraph Client_Layer [Client Layer]
        UI[Streamlit Dashboard]
        CLI[Python Scripts]
    end

    subgraph Agentic_Layer [Intelligence Layer - LangGraph]
        Flow[Stateful Sequential DAG]
        Research[Parallel Research Node]
        Analysis[Risk Evaluation Node]
        Synthesis[Report Generation Node]
    end

    subgraph Server_Layer [MCP Control Plane - FastAPI]
        Router[Tool Router]
        Audit[SQLite Auditor]
        
        subgraph Tools_Collection [MCP Tools Registry]
            RAGTool[rag.search]
            RiskTool[risk.analyze]
            MarketTool[market.get_info]
            NewsTool[news.get_news]
            PolicyTool[policy.check]
        end
    end

    subgraph Infrastructure_Layer [Data & AI Infrastructure]
        Chroma[(ChromaDB Vector Store)]
        BM25[BM25 Keyword Index]
        Ollama[Ollama LLM Engine]
        XEncoder[Cross-Encoder Reranker]
        SQL[(SQLite - mcp.db)]
    end

    %% Data Flow
    UI -->|HTTP POST| Flow
    Flow -->|HTTP /call| Router
    Router -->|Log| Audit
    Audit -->|Save| SQL
    Router -->|Invoke| Tools_Collection
    
    RAGTool -->|Query| Chroma
    RAGTool -->|Keyword| BM25
    RAGTool -->|Score| XEncoder
    RiskTool -->|Inference| Ollama
```

---

## 2. Detailed Implementation Deep Dive

### � Advanced RAG Pipeline (Hybrid + Reranking)
The system implements a state-of-the-art retrieval pipeline to minimize hallucinations:
1.  **Ingestion**: SEC Filings are parsed and split into **2,000 character chunks** with a 200 character overlap. 
2.  **Hybrid Retrieval**:
    *   **Dense**: `sentence-transformers` generate embeddings for ChromaDB vector search.
    *   **Sparse**: `rank_bm25` (BM25Okapi) provides keyword-based relevance.
3.  **Reciprocal Rank Fusion (RRF)**:
    $Score(d) = \sum_{r \in R} \frac{1}{k + r(d)}$
    - This formula combines the ranks from both Dense and Sparse retrieval to create a unified priority list.
4.  **Cross-Encoder Reranking**: 
    - The top 24 fused results are sent to a **Cross-Encoder model** (`ms-marco-MiniLM-L-6-v2`).
    - Unlike bi-encoders (vectors), cross-encoders process the query and document *together* for extreme precision.
    - Only the top 8 results with the highest reranked scores are passed to the LLM.

### 🤖 Agentic Workflow (LangGraph Logic)
The agent operates on a **TypedDict State** that persists throughout the lifecycle of a run:
```python
class AgentState(TypedDict):
    ticker: str
    run_id: str
    risks: List[Dict]       # Accumulated risk assessments
    rag_results: Dict       # Raw evidence per category
    memo_content: str       # Final generated report
    tool_calls: List[Dict]  # Latency and tool audit data
```
- **Node 1: Research**: Uses `asyncio.gather` to trigger 5 parallel RAG searches and 2 external API calls (Market and News).
- **Node 2: Analyze**: Iterates through RAG results. For each category, it calls an LLM with a specialized prompt and enforces **JSON output** for severity and reasoning.
- **Node 3: Synthesis**: Consolidates weighted metrics (Composite Score) and findings into a professional Markdown memo.

### �️ Audit & Persistence Schema
The `mcp.db` (SQLite) serves as the "Black Box" flight recorder:
- **`tool_calls` table**: Stores `run_id`, `tool_name`, `request_json`, `response_json`, and `latency_ms`. This allows for exact reconstruction of any AI decision.
- **`memory_items` table**: Uses a namespaced key-value store to persist run summaries and cross-run context.

---

## 3. Implementation Details: Core Features

### ✅ Quality Gate Implementation
The system calculates a "Needs Review" flag based on multiple signals:
- **Evidence Quantity**: A risk is flagged if `len(evidence) < 2`.
- **Retrieval Quality**: If the average distance in ChromaDB is low, the confidence is penalized.
- **Hallucination Prevention**: The system prompt strictly instructs the LLM: *"If the evidence doesn't answer the question, say so. Do not invent facts."*

### ⚡ Performance & Scalability
- **Concurrency**: By utilizing `FastAPI` (Asynchronous) and `httpx`, the server can handle multiple agent requests simultaneously.
- **LLM Decoupling**: The engine supports `OllamaProvider` for local experimentation and `OpenAIProvider` for high-concurrency production needs, managed via a common `LLMProvider` interface.

### 🍱 Dashboard State Management
Streamlit manages UI state through `st.session_state`:
- **Persistence**: Analysis results are cached so users can switch tabs (Dashboard vs. Chat) without losing data.
- **Reactivity**: The Analyst Chat tool uses `asyncio` to call the `/api/chat` endpoint, adding responses to the `history` list which is then rendered as chat bubbles.

---

## 4. MCP Tools Registry: Implementation Patterns

### 🔌 Tool Structure
Each MCP tool follows a strict contract:
```python
@router.post("/tools/call")
async def call_tool(request: ToolCallRequest):
    # 1. Validate input schema
    # 2. Execute business logic
    # 3. Log to audit database
    # 4. Return structured response
```

### 📦 Core Tool Categories

#### **RAG Tools** (`mcp_server/tools/rag.py`)
- **`rag.search`**: Implements the hybrid retrieval pipeline
  - Input: `{"ticker": "AAPL", "category": "legal", "top_k": 8}`
  - Output: Top-K chunks with scores, metadata, and chunk IDs
  - Tech Stack: ChromaDB (dense) + BM25Okapi (sparse) + Cross-Encoder reranking
  
- **`rag.upsert_chunks`**: Ingests processed SEC filings
  - Embeddings: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions)
  - Metadata: `{ticker, filing_type, chunk_id, source_document}`

#### **Risk Tools** (`mcp_server/tools/risk.py`)
- **`risk.analyze`**: LLM-driven risk evaluation
  - Prompt Engineering: Uses **few-shot examples** to guide severity classification
  - Output Schema: `{"severity": "low|medium|high", "summary": str, "reasoning": str}`
  - Fallback: Rule-based heuristics when Ollama is unavailable

- **`risk.synthesize`**: Report generation
  - Template-driven Markdown generation
  - Risk scoring formula: $Composite = \sum (Severity_{i} \times Confidence_{i})$

#### **Market Tools** (`mcp_server/tools/market.py`)
- **`market.get_ticker_info`**: Real-time market data via `yfinance`
  - Returns: Current price, market cap, P/E ratio, 52-week range
  - Caching: Results cached for 5 minutes to reduce API load

#### **Policy Tools** (`mcp_server/tools/policy.py`)
- **`policy.check_compliance`**: Rule-based validation
  - Example Rule: `debt_to_equity < 2.0` → Flags violations
  - Extensible: JSON-based policy definitions stored in `data/policies/`

#### **Signals Tools** (`mcp_server/tools/signals.py`)
- **`signals.calculate_score`**: Quantitative risk scoring
  - Inputs: Risk severity, confidence, evidence count
  - Outputs: Normalized 0-100 score with quality flags

### 🔍 Audit Logging Flow
Every tool call is logged:
```python
async def log_tool_call(run_id, tool_name, request, response, latency_ms):
    await db.execute(
        "INSERT INTO tool_calls (run_id, tool_name, request_json, response_json, latency_ms) VALUES (?, ?, ?, ?, ?)",
        (run_id, tool_name, json.dumps(request), json.dumps(response), latency_ms)
    )
```

---

## 5. Security & Compliance Architecture

### 🔒 Data Privacy
- **Local-First Design**: All LLM inference runs locally via Ollama (no data leaves the network)
- **SQLite Encryption**: Audit logs stored in encrypted SQLite with WAL mode enabled
- **API Key Management**: Sensitive credentials managed via `.env` files (never committed to Git)

### ✅ Regulatory Compliance
- **Audit Trail**: Every AI decision is logged with timestamps, inputs, and outputs
- **Reproducibility**: Given a `run_id`, the entire analysis can be replayed from `mcp.db`
- **Human-in-the-Loop**: Quality gates flag low-confidence risks for manual review

### 🛡️ Error Handling
- **Graceful Degradation**: If Ollama is down, the system falls back to heuristic risk scoring
- **Timeout Protection**: All API calls have 30-second timeouts with exponential backoff
- **Input Validation**: Pydantic schemas enforce strict type checking on all MCP requests

---

## 6. Testing & Evaluation Framework

### 🧪 Evaluation Metrics

#### **Faithfulness Check** (`eval/faithfulness.py`)
Validates that every claim in the generated memo is supported by cited evidence:
```python
faithfulness_score = (supported_claims / total_claims) * 100
```
- **Goal**: >90% faithfulness (all claims grounded in SEC filings)
- **Technique**: Cross-references memo text with chunk IDs in the risk packet

#### **Latency Analysis** (`eval/latency.py`)
Analyzes tool call performance from audit logs:
```python
SELECT tool_name, AVG(latency_ms), MAX(latency_ms) 
FROM tool_calls 
WHERE run_id = ?
```
- **Benchmarks**:
  - RAG Search: <100ms
  - Risk Analysis: <10s per risk
  - Total Pipeline: <90s

#### **Retrieval Quality** (Manual Evaluation)
- **Precision@K**: Percentage of top-K results that are actually relevant
- **Mean Reciprocal Rank (MRR)**: Measures how quickly the first relevant result appears

### 🧩 Testing Strategy
- **Unit Tests**: Each MCP tool has isolated tests (`tests/test_tools.py`)
- **Integration Tests**: End-to-end workflow validation (`tests/test_agent.py`)
- **Smoke Tests**: Automated checks run on every commit (`scripts/smoke_test.py`)

---

## 7. Deployment & Production Considerations

### 🚀 Deployment Options

#### **Local Development**
```powershell
# Terminal 1: Start MCP Server
uvicorn mcp_server.app:app --reload

# Terminal 2: Start Ollama
ollama serve

# Terminal 3: Launch Streamlit UI
streamlit run streamlit_app.py
```

#### **Docker Deployment** (Recommended for Production)
```dockerfile
FROM python:3.11-slim
COPY . /app
RUN pip install -r requirements.txt
CMD ["uvicorn", "mcp_server.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### **Cloud Deployment**
- **MCP Server**: Deploy to AWS Lambda + API Gateway (serverless)
- **Vector Store**: ChromaDB replaced with Pinecone/Weaviate for cloud-native setup
- **LLM**: Use OpenAI API instead of Ollama for production scale

### 📊 Monitoring & Observability
- **Metrics**: Track tool call latencies, error rates, and LLM token usage
- **Logging**: Structured JSON logs with correlation IDs for distributed tracing
- **Dashboards**: Grafana + Prometheus for real-time performance monitoring

### 🔄 Scaling Considerations
- **Horizontal Scaling**: Deploy multiple MCP server instances behind a load balancer
- **Async Processing**: Use Celery or RabbitMQ for background risk analysis jobs
- **Database**: Migrate from SQLite to PostgreSQL for concurrent writes

---

## 8. Future Enhancements & Roadmap

### 🎯 Short-Term (Next 3 Months)
1. **Multi-Document Analysis**: Compare risks across multiple companies simultaneously
2. **Real-Time Alerts**: Webhook notifications when new SEC filings are detected
3. **Custom Risk Categories**: Allow users to define custom risk frameworks
4. **Export Options**: Generate PDF and PowerPoint versions of risk memos

### 🚀 Medium-Term (6-12 Months)
1. **Fine-Tuned LLM**: Train a specialized model on financial risk assessment data
2. **Graph-Based RAG**: Use Knowledge Graphs to connect related risks across documents
3. **Multi-Agent Collaboration**: Specialized agents for Legal, Financial, and ESG risks
4. **Interactive Dashboards**: Drill-down visualizations with D3.js or Plotly

### 🌟 Long-Term Vision (12+ Months)
1. **Predictive Risk Modeling**: Use historical data to forecast future risk trends
2. **Natural Language Queries**: "Which tech companies have high legal risk exposure?"
3. **Integration Hub**: Connectors for Bloomberg, S&P Capital IQ, and FactSet
4. **Enterprise Features**: Multi-user collaboration, role-based access control, and SSO

---

## 9. Key Takeaways

### ✅ What Makes This System Production-Grade

1. **MCP-First Architecture**: Every AI action is auditable and isolated
2. **Evidence-Driven**: No hallucinations—every claim backed by SEC filings
3. **Hybrid RAG Pipeline**: Combines dense + sparse retrieval with reranking for precision
4. **Local LLM Support**: Privacy-preserving inference with Ollama
5. **Quality Gates**: Automated confidence scoring prevents low-quality outputs
6. **Full Auditability**: SQLite logs enable compliance and debugging

### 🎓 Technical Highlights for Developers

- **LangGraph State Management**: TypedDict-based state enables complex multi-step workflows
- **Asynchronous Design**: `asyncio` + `httpx` for parallel RAG queries and API calls
- **Pydantic Schemas**: Type-safe request/response validation across all tools
- **Cross-Encoder Reranking**: Significantly improves retrieval precision vs. bi-encoders alone
- **Modular LLM Providers**: Easy to swap between Ollama (local) and OpenAI (cloud)

### 📚 Learning Resources

For deeper understanding of the core concepts:
- **MCP Protocol**: [Model Context Protocol Specification](https://modelcontextprotocol.io/)
- **LangGraph**: [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- **RAG Best Practices**: [Advanced RAG Techniques](https://www.pinecone.io/learn/advanced-rag/)
- **Cross-Encoders**: [Sentence Transformers Reranking](https://www.sbert.net/examples/applications/cross-encoder/README.html)

---

**Document Version**: 1.0  
**Last Updated**: January 7, 2026  
**Author**: Finance Risk Review Agent Development Team
