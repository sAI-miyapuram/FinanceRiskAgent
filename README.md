# 🚀 Finance Risk Review Agent

> **Production-grade financial risk analysis powered by LLMs, RAG, and MCP-based auditability.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![LLM: Llama 3.2](https://img.shields.io/badge/llm-llama3.2--1b-orange.svg)](https://ollama.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](file:///LICENSE)
[![Framework: LangGraph](https://img.shields.io/badge/Framework-LangGraph-darkred.svg)](https://langchain-ai.github.io/langgraph/)

An intelligent multi-agent system that analyzes SEC filings to identify, score, and assess financial risks. It generates professional board-level reports with full evidence citations, ensuring transparency and auditability.

---

## 🖼️ Project Gallery

````carousel
![Architecture Overview](file:///docs/assets/architecture.png)
<!-- slide -->
![Interactive Dashboard Mockup](file:///docs/assets/dashboard.png)
````

---

## ✨ Key Innovations

- 🧠 **Agentic Orchestration**: Uses **LangGraph** to manage a multi-step workflow (Research → Analysis → Synthesis) with state persistence.
- 🎯 **Domain-Specific Fine-Tuning**: Features a distillation pipeline to transform Llama 3.2 into a specialized Financial Analyst via LoRA.
- 🛡️ **MCP-First Architecture**: Implements the **Model Context Protocol** for all tool interactions, providing a unified, auditable control plane.
- 🔍 **Citation-First RAG**: Uses hybrid search (semantic + keyword) to retrieve evidence from SEC filings, with chunk-level traceability.
- 📊 **Executive Reporting**: Automatically generates deep-dive risk memos and structured JSON packets for downstream systems.

---

## 🛠️ Technical Stack

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Orchestration** | LangGraph | State management and agent workflow |
| **Intelligence** | Llama 3.2 (1B/3B) | Local LLM inference via Ollama |
| **Vector DB** | ChromaDB / FAISS | RAG storage for SEC filings |
| **API Layer** | FastAPI | MCP server implementation |
| **UI** | Streamlit | Interactive analysis dashboard |
| **Training** | Unsloth / HuggingFace | Efficient LoRA fine-tuning |

---

## 🚀 Quick Start

### 1. Environment Setup
```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. LLM Configuration (Ollama)
Ensure [Ollama](https://ollama.ai) is installed and running.
```powershell
ollama pull llama3.2:1b
ollama serve
```

### 3. Execution Steps (Run the Platform)

To launch the full system, use the unified startup script which initializes both the MCP backend and the Streamlit frontend:

```powershell
# Unified Startup (Recommended)
python scripts/start_app.py
```

#### Manual Execution (Granular Control)
If you prefer to run components separately for debugging:

1. **Start the MCP Server**:
   ```powershell
   python mcp_server/app.py
   ```
   *Available at: `http://127.0.0.1:8000`*

2. **Launch the Dashboard**:
   ```powershell
   streamlit run streamlit_app.py
   ```
   *Available at: `http://127.0.0.1:8501`*

3. **Verify Connection**:
   Ensure the Streamlit UI indicates "MCP Connected" in the status indicator.

---

## 🛠️ Developer Workflows

### Data Ingestion
Before running analysis on a new ticker, ingest the latest SEC filings:
```powershell
python scripts/ingest_sec.py --ticker MSFT
```

### Running a Risk Memo (CLI)
Generate a full PDF-style markdown memo without the UI:
```powershell
python scripts/run_memo.py --ticker TSLA
```

For detailed technical insights, refer to our specialized guides:

| Guide | Description |
| :--- | :--- |
| [Technical Functional Guide](file:///docs/TECHNICAL_FUNCTIONAL_GUIDE.md) | Deep dive into system architecture and data flows. |
| [Optimization Guide](file:///docs/OPTIMIZATION_GUIDE.md) | Details on inference speed and memory usage. |
| [Project Status](file:///docs/PROJECT_STATUS.md) | Roadmap and current implementation progress. |
| [Fine-Tuning Documentation](file:///finetune/README.md) | Instructions for the distillation pipeline. |

---

## 🤝 Contributing & License

Contributions are welcome! Please see [CONTRIBUTING.md](file:///CONTRIBUTING.md) for guidelines.
This project is licensed under the **MIT License** - see the [LICENSE](file:///LICENSE) file for details.

---

## 🙏 Acknowledgments

- **LangChain/LangGraph**: For the robust agentic orchestration.
- **Ollama**: For accessible local LLM inference.
- **Unsloth**: For making local fine-tuning possible on consumer hardware.

