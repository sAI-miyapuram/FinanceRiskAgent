# Finance Risk Review Agent - Fine-Tuning Guide

This directory contains utility scripts and data for fine-tuning the LLM to provide expert-level financial risk assessments.

## 🎯 Fine-Tuning Goal
The objective is to specialize a small model (e.g., `llama3.2:1b`) to:
1.  **Produce perfect JSON**: Ensure the output always matches our audit schema.
2.  **Domain Expertise**: Teach the model specific financial terminologies and risk patterns found in SEC filings.
3.  **Evidence-Based Reasoning**: Improve the model's ability to link risk assessments directly to raw evidence chunks.

## 🏗️ The Pipeline

### 1. Data Preparation (Distillation)
We use a **Teacher-Student Distillation** pattern:
- **Teacher**: A larger model (`llama3` 8B or cloud-based) analyzes raw SEC chunks and generates "Golden" assessments.
- **Student**: The smaller model (`llama3.2:1b`) is trained to mimic the Teacher's expert output using LoRA.

**Run dataset preparation:**
```powershell
python finetune/prepare_dataset.py
```
This generates `finetune/data/risk_analysis_train.jsonl`.

### 2. Training (LoRA/QLoRA)
For local training, we recommend [Unsloth](https://github.com/unslothai/unsloth). It is 2x faster and uses 70% less memory.

**Template for Training:**
We use the Alpaca format for training:
- **Instruction**: "Analyze the financial risks in the provided SEC evidence for [Topic]."
- **Input**: Raw text from the filing.
- **Output**: Structured JSON assessment.

### 3. Deployment
Once trained, the resulting LoRA adapter can be:
1.  Exported to GGUF format for use in **Ollama**.
2.  Loaded directly via HuggingFace's `peft` library in our MCP server.

## 📊 Evaluation
After fine-tuning, run the evaluation script:
```powershell
python scripts/test_e2e.py
```
Monitor the `TEST_RESULTS.md` to see improvements in risk score accuracy and JSON validation rates.
