# End-to-End Implementation Guide: Finance Risk Review Agent

## 1. Executive Summary
The **Finance Risk Review Agent** is a sophisticated AI-powered application designed to analyze company financial documents (SEC filings), market data, and news to identify potential risks. It uses a **Agentic Workflow** orchestrated by LangGraph, interacting with a **Model Context Protocol (MCP)** server that provides specialized tools for data retrieval and analysis.

---

## 2. High-Level Architecture

The system follows a micro-service-like architecture where the specialized "brain" (Agent) runs client-side (embedded in Streamlit) and calls out to a robust "tool server" (MCP Server).

### Architecture Diagram

```mermaid
graph TD
    User[User / Analyst] -->|Interacts| UI[Streamlit UI]
    
    subgraph "Client Side (Agent Host)"
        UI -->|Triggers| Agent[LangGraph Agent]
        Agent -->|State Management| State[Agent State]
        
        subgraph "Agent Nodes"
            Ingest[Ingestion Node]
            Res[Research Node]
            Analyze[Analysis Node]
            Synth[Synthesis Node]
        end
        
        Agent --> Ingest --> Res --> Analyze --> Synth
    end
    
    subgraph "Server Side (MCP Server)"
        MCP[FastAPI MCP Server]
        
        subgraph "Tools Capabilities"
            T_SEC[SEC Access]
            T_RAG[RAG Vector Store]
            T_Market[Market Data (yfinance)]
            T_Risk[Risk Engine (LLM)]
        end
        
        MCP --> T_SEC
        MCP --> T_RAG
        MCP --> T_Market
        MCP --> T_Risk
    end
    
    subgraph "Data Storage"
        DB[(SQLite - Audit/State)]
        Vector[(ChromaDB - Vectors)]
        Files[SEC Filings / JSON Reports]
    end
    
    T_SEC -->|Reads/Writes| Files
    T_RAG -->|Queries| Vector
    T_Risk -->|Logs| DB
    
    Agent -->|HTTP /call| MCP
```

---

## 3. Implementation Details by Component

### A. Frontend (Streamlit)
**File:** `streamlit_app.py`
- **Purpose**: Provides the interactive dashboard for users.
- **Key Features**:
  - **Landing Page**: "How It Works" and "Recent Reports" sections.
  - **Dashboard**: Tabbed interface (Overview, Risk Analysis, Ask AI, Full Report).
  - **Visualization**: Interactive stock charts (Plotly) and risk distribution graphs.
  - **Chat Interface**: Async chat UI to Ask AI questions about the analysis.
- **Technical Implementation**:
  - Uses `asyncio` to run the agent workflow without blocking the UI.
  - Manages session state (`st.session_state`) for analysis results and chat history.
  - Reads generated JSON reports from `outputs/` directory for historical view.

### B. Agent Orchestrator (LangGraph)
**File:** `agents/graph.py` & `agents/nodes/*.py`
- **Purpose**: Defines the logical steps (workflow) the AI follows.
- **Nodes**:
  1.  **`ingestion_node`**: Checks if 10-K/10-Q filings exist. If not, calls MCP to fetch and index them.
  2.  **`research_node`**: Fetches market data (price, P/E) and searches vector DB for risk keywords.
  3.  **`analyze_node`**: Aggregates gathered evidence and uses LLM to assess severity (Low/Medium/High/Critical).
  4.  **`synthesize_node`**: Formats the final "Risk Packet" JSON and produces the executive summary.
- **Technical Implementation**:
  - Uses `langgraph.graph.StateGraph` to define the DAG (Directed Acyclic Graph).
  - Passes a strictly typed `AgentState` dictionary between nodes.

### C. Backend (MCP Server)
**File:** `mcp_server/app.py`
- **Purpose**: A FastAPI server that exposes "tools" as API endpoints.
- **Technical Implementation**:
  - **Tools**: Defined in `mcp_server/tools/`.
  - **Audit Logging**: Every tool call is logged to `mcp.db` (SQLite) via `tools/audit.py`.
  - **LLM Integration**: Uses `mcp_server/llm/` to interface with Ollama or OpenAI.

### D. Core Logic & Tools
-   **`mcp_server/tools/risk.py`**: The "brain" of the risk assessment. Contains `assess_risk` which prompts the LLM with retrieved evidence to generate a structured JSON assessment. *Robustness Feature*: Includes regex fallback for parsing malformed LLM outputs.
-   **`mcp_server/tools/sec.py`**: Interface to SEC EDGAR. Downloads and parses HTML filings.
-   **`mcp_server/tools/rag.py`**: Handles embedding chunks and retrieving them from ChromaDB.
-   **`mcp_server/tools/market.py`**: Uses `yfinance` to get real-time stock data.

---

## 4. Functional Workflow (Step-by-Step)

### Scenario: User analyzes "Tesla (TSLA)"

1.  **User Action**: User selects "TSLA" in Streamlit sidebar and clicks "Check Risks".
2.  **Initialization**: `streamlit_app.py` sets `is_analyzing=True` and calls `run_agent_workflow("TSLA")`.
3.  **Agent Start**: `agents/graph.py` initializes state with `ticker="TSLA"`.
4.  **Step 1: Ingestion**:
    *   `ingestion_node` asks MCP: "Do we have filings for TSLA?"
    *   If No: MCP downloads 10-K, chunks it, embeds it, and stores in ChromaDB.
5.  **Step 2: Research**:
    *   `research_node` calls MCP `market.get_ticker_info` (Price, Cap).
    *   It loops through key risk categories (Liquidity, Regulatory, etc.) and calls MCP `rag.search`.
6.  **Step 3: Analysis**:
    *   `analyze_node` receives RAG results.
    *   It calls MCP `risk.analyze` for each category.
    *   MCP sends evidence to LLM: "Given these text chunks, how severe is the liquidity risk?"
    *   LLM responds with JSON (Severity: High, Reasoning: ...).
7.  **Step 4: Synthesis**:
    *   `synthesize_node` compiles all risks into a `risk_packet`.
    *   It saves the packet to `outputs/TSLA_..._risk_packet.json`.
    *   It returns the result to Streamlit.
8.  **Display**:
    *   Streamlit detects the result.
    *   Renders the "Overview" tab with the stock chart and top risks.

---

## 5. File Structure Reference

| Directory / File | Purpose |
| :--- | :--- |
| **`streamlit_app.py`** | Main entry point for the UI. |
| **`agents/`** | Contains the workflow logic. |
| ├── `graph.py` | Defines the flow order (Ingest -> Research -> Analyze). |
| ├── `nodes/` | Individual steps of the workflow. |
| ├── `state.py` | Defines the data structure passed between steps. |
| **`mcp_server/`** | The backend server. |
| ├── `app.py` | FastAPI application setup. |
| ├── `tools/` | Tool implementations (risk, sec, rag, market). |
| ├── `llm/` | LLM configuration (Ollama/OpenAI providers). |
| **`outputs/`** | Where generated reports (`.json`) are saved. |
| **`data/`** | Raw downloaded filings and parsed text chunks. |
| **`utils/stocks.csv`** | List of supported companies for the UI dropdown. |

---

## 6. Technical Implementation Highlights

### Robust JSON Parsing
In `mcp_server/tools/risk.py`, we implemented a fault-tolerant parser for LLM responses. Since LLMs can be unpredictable, we use:
1.  **JSON extraction**: Attempt to find `{...}` block.
2.  **Regex Fallback**: If JSON fails, regex patterns extract `severity`, `summary`, and `reasoning` directly from the text fields.

### Asynchronous Execution
Both the Agent and the UI use `asyncio`.
-   **Streamlit**: Uses `asyncio.run()` to execute the agent workflow without freezing the main thread entirely (though Streamlit is synchronous by nature, we bridge it).
-   **MCP Client**: The agent uses `httpx.AsyncClient` to make non-blocking calls to the local MCP server.

### Persistence
-   **Artifacts**: Every run generates a JSON file in `outputs/` containing the full analysis.
-   **Memories**: The MCP server uses SQLite (`mcp.db`) to record an audit trail of every tool call, inputs, and outputs for debugging and compliance.
