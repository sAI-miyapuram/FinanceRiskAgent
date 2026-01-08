# 🚀 Finance Risk Review Agent

> **Production-grade financial risk analysis powered by LLMs, RAG, and MCP-based auditability.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![LLM: Llama 3.2](https://img.shields.io/badge/llm-llama3.2--1b-orange.svg)](https://ollama.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

An intelligent agent system that analyzes SEC filings to identify and assess financial risks, generating professional board-level reports with full evidence citations.

---

## ✨ Features

- 🧠 **Optimized Inference**: Defaulted to `llama3.2-1b` for lightning-fast local analysis.
- 🎯 **Fine-Tuning Ready**: Built-in synthetic data generation and LoRA training pipeline.
- 🔍 **Evidence-Driven**: Every risk backed by chunk-level citations from SEC filings.
- 📊 **Interactive Dashboard**: Full Streamlit UI with risk scoring and historical trends.
- 🛡️ **MCP Control Plane**: All agent actions routed through auditable, unified tools.
- 📝 **Board-Ready Reports**: Automated generation of deep-dive risk memos.

---

## 🛠️ Quick Start

### 1. Environment Setup
```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. LLM Configuration (Ollama)
```powershell
ollama pull llama3.2:1b
ollama serve
```

### 3. Launch the Platform
Run the unified startup script:
```powershell
python scripts/start_app.py
```
*   **MCP Server**: http://127.0.0.1:8000
*   **Streamlit UI**: http://127.0.0.1:8501

---

## 🏗️ Architecture

The system follows a strict **MCP-First** (Model Context Protocol) design. Every capability (RAG search, market data, news) is exposed as a unified tool, ensuring full auditability in `mcp.db`.

```bash
Research Node ──▶ Analysis Node ──▶ Synthesis Node
      │                  │                   │
      ▼                  ▼                   ▼
  rag.search      risk.analyze       risk.synthesize
  market.get_*    policy.check       (LLM Summaries)
  news.get_*      signals.score
```

---

## 🧠 Fine-Tuning Pipeline

Transform the general model into a domain expert using our distillation pipeline:

1.  **Extract & Label**: Generate high-quality training pairs using a larger teacher model.
    ```powershell
    python finetune/prepare_dataset.py
    ```
2.  **Evaluate**: Establish a baseline before training.
    ```powershell
    python scripts/evaluate_risk.py
    ```
3.  **Train**: Use LoRA/Unsloth for efficient local fine-tuning.
    ```powershell
    python finetune/train_lora.py
    ```

---

## 📊 Evaluation & Audit

- **End-to-End Tests**: `python scripts/test_e2e.py`
- **Baseline Scoring**: `python scripts/evaluate_risk.py`
- **Audit Logs**: View all low-level agent actions in `mcp.db`.

---

## 🤝 Project Structure

- `agents/`: Core LangGraph logic and node definitions.
- `mcp_server/`: Fast API implementation of the Model Context Protocol.
- `finetune/`: Data preparation and LoRA training scripts.
- `scripts/`: Operational tools for ingestion, testing, and evaluation.
- `data/`: Parsed SEC filings and vector indices.

---

## 🙏 Acknowledgments

- **LangGraph**: For the robust agentic orchestration.
- **Ollama**: For accessible local LLM inference.
- **Unsloth**: For making local fine-tuning possible on consumer hardware.
