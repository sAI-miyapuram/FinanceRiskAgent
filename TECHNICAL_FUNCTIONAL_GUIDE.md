# Technical & Functional Implementation Guide: Finance Risk Review Agent

This document provides a deep-dive into the technical architecture, functional workflows, and domain-specific logic of the Finance Risk Review Agent.

---

## 1. Executive Summary: The "MCP-First" Paradigm

### Visual Architecture
| Stylized View | Standard Enterprise View |
| :--- | :--- |
| ![Stylized Architecture](docs/images/system_architecture.png) | ![Standard Architecture](docs/images/standard_architecture.png) |

### Complete Data Flow: From Request to Response
![Data Flow Diagram](docs/images/data_flow.png)

### Standard Data Flow Diagram (DFD)
This diagram illustrates the complete flow from user interaction to agent response, incorporating all UI functionalities, specific agents, all MCP tools, and the RAG pipeline.

```mermaid
graph TD
    %% Entities
    User((User))
    
    %% UI Layer
    subgraph UI [Streamlit UI]
        InputTicker[Ticker Selection]
        InputQuery[Chat Query]
        ActionAnalyze[Analyze Button]
        DisplayReport[Risk Report Display]
        DisplayChat[Chat Interface]
        DisplayChart[Stock Chart]
    end

    %% External Data (UI Level)
    ExtYF[yfinance API]

    %% Backend Layer
    subgraph Backend [MCP Server / Agent Logic]
        %% Agents
        subgraph Agents [Agent Layer]
            ChatAgent[Chat Agent]
            RiskGraph[Risk Analysis Graph]
            
            subgraph AgentNodes [Graph Nodes]
                IngestNode[Ingestion Node]
                ResearchNode[Research Node]
                AnalyzeNode[Analysis Node]
                SynthNode[Synthesis Node]
            end
        end

        %% RAG Pipeline
        subgraph RAG [RAG Pipeline]
            Embedder[Embeddings Provider]
            VectorDB[(ChromaDB / SQLite)]
            Reranker[Cross Encoder Reranker]
            HybridSearch[Hybrid Searcher]
        end

        %% MCP Tools Cluster
        subgraph Tools [MCP Tools]
            ToolSEC[sec]
            ToolMarket[market]
            ToolNews[news]
            ToolRisk[risk]
            ToolAudit[audit]
            ToolDB[db]
            ToolDelta[delta]
            ToolMemory[memory]
            ToolPolicy[policy]
            ToolRag[rag]
            ToolScenarios[scenarios]
            ToolSignals[signals]
            ToolVision[vision]
        end
    end

    %% Flows from User
    User --> InputTicker
    User --> InputQuery
    User --> ActionAnalyze

    %% Flows within UI
    InputTicker --> ExtYF
    ExtYF --> DisplayChart
    ActionAnalyze --> RiskGraph
    InputQuery --> ChatAgent

    %% Agent Flow Connection
    RiskGraph --> IngestNode
    IngestNode --> ResearchNode
    ResearchNode --> AnalyzeNode
    AnalyzeNode --> SynthNode

    %% Tool Usage - Ingestion
    IngestNode --> ToolSEC
    IngestNode --> ToolRag
    
    %% Tool Usage - Research using RAG
    ResearchNode --> HybridSearch
    
    %% RAG Internal Flow
    HybridSearch --> VectorDB
    HybridSearch --> Reranker
    VectorDB --> Reranker
    
    %% Tool Usage - Analysis
    AnalyzeNode --> ToolRisk
    AnalyzeNode --> ToolPolicy
    AnalyzeNode --> ToolSignals
    AnalyzeNode --> ToolMarket
    AnalyzeNode --> ToolNews
    AnalyzeNode --> ToolVision
    
    %% Tool Usage - Synthesis
    SynthNode --> ToolRisk
    SynthNode --> ToolScenarios
    SynthNode --> ToolDelta
    
    %% Tool Usage - Chat
    ChatAgent --> ToolMemory
    ChatAgent --> HybridSearch
    ChatAgent --> ToolRag

    %% Tool Base Interactions
    ToolSEC --> RAG
    ToolRag --> RAG
    ToolMemory --> VectorDB
    ToolAudit --> VectorDB
    ToolDB --> VectorDB

    %% Response Flow
    SynthNode --> DisplayReport
    ChatAgent --> DisplayChat
    
    %% Final Display
    DisplayReport --> User
    DisplayChat --> User
```

### Functional Interconnectivity Schematic
![Detailed Connectivity](docs/images/detailed_connectivity.png)

### Standard UML Component Diagram
![UML Connectivity](docs/images/uml_connectivity.png)

### A Layman's Guide: How it all fits together
![Layman's Guide](docs/images/layman_guide.png)

### Computational Flow (Mermaid): The Master Connectivity Blueprint

```mermaid
flowchart TD
    %% ----------------------------------------------------
    %% UI Layer
    %% ----------------------------------------------------
    subgraph UI ["1. USER INTERFACE (Streamlit Layer)"]
        W1[Ticker Select]
        W2[Query Input]
        W3[Check Risks Button]
        W4[AI Chat Widget]
        W5[PDF Memo Export]
    end

    %% ----------------------------------------------------
    %% Orchestration Layer
    %% ----------------------------------------------------
    subgraph Agent ["2. AGENTIC BRAIN (LangGraph Engine)"]
        Init[State Initialization]
        Node1[Ingestion Node]
        Node2[Research Node]
        Node3[Analysis Node]
        Node4[Synthesis Node]
        
        Init --> Node1 --> Node2 --> Node3 --> Node4
    end

    %% ----------------------------------------------------
    %% Communication Interface
    %% ----------------------------------------------------
    Bridge{{"MCP Gateway (HTTP/JSON-RPC)"}}

    %% ----------------------------------------------------
    %% Knowledge Layer (RAG)
    %% ----------------------------------------------------
    subgraph RAG ["3. KNOWLEDGE PIPELINE (RAG)"]
        S1[SEC EDGAR Fetcher]
        S2[Token Chunker]
        S3[all-MiniLM-L6 Embeddings]
        S4[(ChromaDB Vector Store)]
        S5[BM25 Keyword Index]
        S6[Cross-Encoder Reranker]
        
        S1 --> S2 --> S3 --> S4
        S4 & S5 --> S6
    end

    %% ----------------------------------------------------
    %% Tool Layer (14 MCP Tools)
    %% ----------------------------------------------------
    subgraph Tools ["4. WORKER CLUSTER (14 MCP Tools)"]
        subgraph T_Data ["Data Tools"]
            t1[sec.search]
            t2[sec.get_html]
            t3[market.info]
            t4[market.price]
            t5[news.ticker]
        end
        subgraph T_Anz ["Analysis Tools"]
            t6[risk.analyze]
            t7[risk.synthesize]
            t8[signals.scoring]
            t9[policy.check]
        end
        subgraph T_Ctx ["Context Tools"]
            t10[memory.put]
            t11[memory.search]
            t12[rag.search]
            t13[rag.upsert]
        end
        subgraph T_Vis ["Vision"]
            t14[vision.analyze]
        end
    end

    %% ----------------------------------------------------
    %% Intelligence Layer
    %% ----------------------------------------------------
    subgraph AI ["5. INTELLIGENCE (LLM Pool)"]
        L1[Llama 3.2 1B - Chat/Speed]
        L2[Risk-Analyst - LoRA Fine-tuned Specialist]
    end

    %% ----------------------------------------------------
    %% Persistence Layer
    %% ----------------------------------------------------
    Audit[(SQLite mcp.db: Audit Trail)]

    %% ----------------------------------------------------
    %% Final Connectivity Wiring
    %% ----------------------------------------------------
    W1 & W2 & W3 --> Init
    Node1 -->|Call| Bridge --> t1 & t2 & t13
    Node2 -->|Search| Bridge --> t12 --> RAG
    Node3 -->|Grader| Bridge --> t6 & t8 & t9 & t14
    Node4 -->|Writer| Bridge --> t7
    
    t6 & t14 --> AI
    Bridge --> Audit
    Node4 --> W5
    W4 --> L1
```

### Deep Technical Connectivity: How Components Work Together

| From Component | To Component | Payload / Data Flow | Protocol |
| :--- | :--- | :--- | :--- |
| **Streamlit UI** | **LangGraph Agent** | Ticker Symbol, User Query, Session State | In-process Python Call |
| **LangGraph Nodes** | **MCP Gateway** | Tool Name (e.g., `assess_risk`), Arguments (`risk_type`) | HTTP/JSON-RPC |
| **MCP Gateway** | **Audit Database** | Timestamp, Tool Input/Output, Execution Time | SQL (SQLAlchemy) |
| **Risk Tool** | **Hybrid RAG** | `risk_type` queries (e.g., "liquidity problems") | Internal Python Import |
| **Hybrid RAG** | **ChromaDB** | Vector Embeddings (all-MiniLM-L6-v2) | Vector API |
| **Hybrid RAG** | **Reranker** | Top 20 retrieved candidate chunks | Cross-Encoder Inference |
| **Risk Tool** | **LLM Providers** | Combined Evidence + Calibrated Prompt | Provider Class Interface |
| **LLM Providers** | **Ollama / Transformers** | Formatted System/User JSON Prompts | REST API / GPU Memory |

---

## 2. Technical Architecture & File Structure
- **Agents:** LangGraph (Stateful, cyclic workflows)
- **Orchestration:** Model Context Protocol (MCP) tool-calling
- **Data Retrieval:** Hybrid RAG (ChromaDB + BM25 + Cross-Encoder Reranking)
- **LLMs:** Local Ollama (`llama3.2-1b`, `llama3`) + Fine-tuned Transformers (`risk-analyst`)
- **Frontend:** Streamlit with Glassmorphism Design
- **Persistence:** SQLite (`mcp.db`) for audit trails and session memory

---

## 2. Technical Architecture & File Structure

### 📁 `mcp_server/`: The Logic Engine
This is the heart of the system, exposing capabilities via a FastAPI server.

- **`app.py`**: The entry point. Registers all tools and defines the REST API.
- **`tools/`**: Domain-specific capability modules.
    - **`risk.py`**: THE CORE ENGINE. Contains the risk assessment logic, severity calibration, and memo generation.
    - **`rag.py`**: Interface for the RAG search engine.
    - **`market.py`**: Fetches real-time data via `yfinance`.
    - **`policy.py`**: Validates risks against internal investment policies.
    - **`signals.py`**: Analyzes technical signals (RSI, Moving Averages).
- **`rag/`**: The retrieval pipeline.
    - **`rag.py`**: Hybrid search implementation (vector + keyword).
    - **`reranker.py`**: Uses a Cross-Encoder to re-rank results for maximum precision.
- **`llm/`**: The intelligence layer.
    - **`providers.py`**: Abstraction for Ollama and Transformers (GPU) models.
    - **`model_config.py`**: Defines fallback chains (`1B` for speed, `Fine-tuned` for quality).
- **`database.py` & `models.py`**: Manage `mcp.db`, storing every tool call for compliance.

### 📁 `agents/`: The Brain
Uses LangGraph to define a multi-step research and analysis workflow.

- **`graph.py`**: Defines the workflow DAG (Directed Acyclic Graph).
- **`state.py`**: Manages the shared memory/state across the agent nodes.
- **`nodes/`**:
    - **`ingestion.py`**: Ensures SEC filings for the ticker are downloaded and indexed.
    - **`research.py`**: Executes search queries across multiple risk dimensions.
    - **`analyze.py`**: Aggregates RAG results and calls the MCP `assess_risk` tool.
    - **`synthesize.py`**: Combines all findings into a final PDF-ready memo.

### 📁 `finetune/`: The Specialist
Tools for creating the `risk-analyst` model.

- **`train_lora.py`**: Fine-tunes a base model using "Low-Rank Adaptation" on financial risk datasets.
- **`prepare_dataset.py`**: Processes SEC 10-K "Item 1A" (Risk Factors) into training pairs.
- **`merge_model.py`**: Merges LoRA weights for deployment.

### 📁 `scripts/`: Operations & Validation
- **`optimize_llm.py`**: Benchmarks models for latency vs. quality.
- **`validate_analyst.py`**: Critical testing suite for severity calibration and faithfulness.
- **`ingest_sec.py`**: Direct command-line utility for data ingestion.

---

## 3. How it Works: The Functional Workflow

### Step 1: Data Ingestion & Indexing
When you select a ticker (e.g., AAPL), the **Ingestion Node** checks if the data exists. If not, it calls the `SEC EDGAR` API, downloads the 10-K, splits it into chunks (approx. 1000 tokens), and stores them in **ChromaDB**.

### Step 2: High-Precision RAG Retrieval
The **Research Node** doesn't just do a simple search. It uses **Hybrid Retrieval**:
1. **Vector Search:** Finds conceptually similar text.
2. **BM25 Search:** Finds exact keyword matches (e.g., "debt covenant").
3. **Reciprocal Rank Fusion (RRF):** Combines both scores.
4. **Cross-Encoder Reranking:** A small model reviews the Top 20 results and picks the Top 10 most relevant chunks to send to the Analyst.

### Step 3: Risk Assessment & "Decisive Calibration"
The **Analysis Node** calls the `assess_risk` tool. This is where the finance logic happens:
- **LLM Prompting:** The prompt instructs the model to be a "Ruthless Auditor."
- **Severity Mapping:** The system takes the LLM's `threat_score` (1-10) and maps it:
    - `9-10`: CRITICAL (Existential threat)
    - `6-8`: HIGH (Material damage)
    - `4-5`: MEDIUM (Notable issue)
    - `1-3`: LOW (Routine)
- **Calibration Guards:** If the model says "Medium" but the text mentions "Going Concern," a Python override forces it to **CRITICAL**.

### Step 4: Quality Gate & Audit
Every analysis passes through a **Quality Gate**:
- **Insufficient Evidence:** If less than 2 chunks are found, confidence is cut by 50% and a `⚠️ NEEDS REVIEW` flag is added.
- **Audit Trail:** The exact evidence chunks, scores, and model versions are saved to `mcp.db`.

---

## 4. Finance Domain Logic: Evaluating Risks

The agent evaluates risks based on institutional finance standards:

1. **Liquidity Risk:** 
    - *Key Indicators:* Cash-to-debt ratios, "substantial doubt about going concern," credit facility expirations.
    - *Calibration:* Any mention of "insolvency" or "default" triggers a CRITICAL/HIGH rating.

2. **Legal & Regulatory Risk:**
    - *Key Indicators:* Pending class actions, DOJ/SEC investigations, FDA rejections (for biotech).
    - *Calibration:* "Materially adverse" settlements are rated HIGH.

3. **Operational Risk:**
    - *Key Indicators:* Supply chain single-points-of-failure, cybersecurity breaches, concentration risk (e.g., "Customer A accounts for 30% of revenue").
    - *Calibration:* Heavy dependencies on single suppliers are rated MEDIUM/HIGH.

4. **Guidance & Market Risk:**
    - *Key Indicators:* Missing projections, macroeconomic headwinds (interest rates, inflation).
    - *Calibration:* Routine interest rate exposure is rated LOW/MEDIUM.

---

## 5. Model Engineering: From Distillation to Deployment

### Fine-Tuning (Model IQ)
The `risk-analyst` model was fine-tuned on 5,000+ examples of SEC Risk Factors. This allows the model to understand complex financial legalese that base models (like standard Llama) might miss.

### Distillation & Quantization (Speed)
To run locally on standard hardware:
1. **Distillation:** The knowledge from larger models (like Llama-70B) was used to train the `1B` model via specialized prompting.
2. **Quantization:** Models are converted to 4-bit or 8-bit formats via Ollama, reducing memory usage from 40GB+ down to 1.3GB (`llama3.2-1b`) while retaining ~90% of reasoning capability.

### Fallback Chain (Reliability)
The system uses an intelligent chain:
1. **Default (`llama3.2-1b`)**: Used for the Chat UI for 5-10 second response times.
2. **Secondary (`risk-analyst`)**: Used for full PDF memo generation where quality is paramount.
3. **Tertiary (`llama3`)**: General purpose fallback if specialized models fail.

---

## 6. How to Use & Extend

### Adding a New Tool
1. Create a function in `mcp_server/tools/`.
2. Register it in `mcp_server/app.py`'s `tool_registry`.
3. The Agent will automatically see the new tool and decide when to use it based on its description.

### Improving RAG
- Adjust `RAG_TOP_K` in `.env` to provide more context.
- Update `mcp_server/rag/reranker.py` with a different Cross-Encoder for better relevance.

---

**This project represents a state-of-the-art implementation of "Agentic RAG" specifically tailored for the high-stakes environment of financial risk analysis.**
