# LLM Performance Optimization & Analyst Validation Guide

## Overview

This guide documents the optimization and validation framework for the Finance Risk Review Agent's LLM-powered analyst decisions.

---

## 🚀 Performance Optimizations Applied

### 1. **Model Configuration Updates**

**Changes Made:**
- **Default Model:** Changed from `risk-analyst` (transformers) to `llama3.2-1b` (Ollama)
  - **Rationale:** 1B model provides 3-5x faster inference while maintaining acceptable quality
  - **Expected Impact:** Chat API responses <30s vs previous >60s

- **Fallback Chain:** Implemented intelligent model fallback
  ```python
  FALLBACK_CHAIN = ["llama3.2-1b", "risk-analyst", "llama3"]
  ```
  - Tries fastest model first (llama3.2-1b)
  - Falls back to fine-tuned model if available (risk-analyst)
  - Ultimate fallback to standard llama3

**Benefits:**
- ✅ Faster response times (target <30s for chat) - ✅ Automatic failover if a model is unavailable
- ✅ Maintains quality through fallback to fine-tuned model
- ✅ Environment variable override: `DEFAULT_MODEL=llama3 python ...`

### 2. **Provider Optimization**

**Enhanced Risk Provider:**
- Implements smart model selection with try/catch fallback
- Caches loaded models to avoid re-initialization
- Prints loaded model for transparency

**Code Location:** `mcp_server/tools/risk.py` - `get_risk_provider()`

---

## 🧪 Validation Framework

### New Validation Tools Created

#### 1. **LLM Performance Benchmark** (`scripts/optimize_llm.py`)

**Purpose:** Test and compare different LLM configurations for speed and quality

**Features:**
- Tests multiple models with standardized prompts
- Measures latency (avg, min, max, P95)
- Calculates success rates and quality scores
- Provides recommendations for optimal model selection

**Usage:**
```powershell
python scripts/optimize_llm.py
```

**Output:**
- Console report with performance table
- JSON report saved to `outputs/llm_benchmark_*.json`

**Metrics Tracked:**
- Average Latency (ms)
- P95 Latency (ms)
- Success Rate (%)
- Quality Score (0-100%)

#### 2. **Analyst Decision Validator** (`scripts/validate_analyst.py`)

**Purpose:** Comprehensive validation of analyst agent decision quality

**Validation Dimensions:**

1. **Severity Calibration**
   - Tests if severity ratings (low/medium/high/critical) match expected levels
   - Example: Critical liquidity risk should be rated "high" or "critical"

2. **Confidence Range**
   - Validates confidence scores are within expected ranges
   - Tests: High-evidence cases should have >0.7 confidence

3. **Evidence Citation**
   - Ensures sufficient evidence chunks are referenced
   - Minimum requirement: 2 chunks per risk

4. **Reasoning Quality**
   - Checks if analysis mentions key concepts
   - Validates: Going concern mentioned for insolvency risks
   - Validates: Quantification present for litigation risks

5. **Faithfulness**
   - Verifies claims are grounded in evidence
   - Prevents hallucinations
   - Target: >70% of sentences supported by evidence

**Usage:**
```powershell
python scripts/validate_analyst.py
```

**Test Cases Included:**
- ✅ High Liquidity Risk (going concern scenario)
- ✅ Medium Legal Risk (litigation with uncertainty)
- ✅ Low Operational Risk (routine improvements)
- ✅ Critical Regulatory Risk (FDA rejection)
- ✅ Ambiguous Guidance Risk (vague forward statements)

**Output:**
- Detailed console report with pass/fail status
- JSON report saved to `outputs/validation_report_*.json`

---

## 📊 Expected Results

### Performance Benchmarks

| Model | Expected Avg Latency | Expected Quality | Recommended Use |
|-------|---------------------|------------------|-----------------|
| **llama3.2-1b** | 5-15s | 75-85% | ✅ **Default** - Chat, real-time analysis |
| **risk-analyst** | 10-30s | 85-95% | Fine-tuned tasks, batch processing |
| **llama3:latest** | 20-45s | 80-90% | Fallback for complex cases |
| **gpt-oss:20b** | 40-90s | 90-95% | High-quality batch analysis |
| **gemma3:27b** | 60-120s | 90-95% | Offline deep-dive reports |

### Validation Success Criteria

| Metric | Target | Acceptable | Needs Improvement |
|--------|--------|------------|-------------------|
| **Overall Pass Rate** | ≥80% | ≥60% | <60% |
| **Severity Calibration** | ≥90% | ≥70% | <70% |
| **Faithfulness Score** | ≥85% | ≥70% | <70% |
| **Evidence Citation** | 100% | ≥90% | <90% |

---

## 🔧 How to Use

### 1. Run Performance Benchmark

```powershell
# Activate virtual environment
.\venv\Scripts\activate

# Run benchmark
python scripts/optimize_llm.py
```

**What it does:**
- Tests llama3.2-1b, risk-analyst, and llama3
- Measures latency and quality for 3 test prompts
- Generates recommendations

### 2. Run Decision Validation

```powershell
# Run validation suite
python scripts/validate_analyst.py
```

**What it does:**
- Tests 5 different risk scenarios
- Validates severity, confidence, evidence, reasoning
- Checks faithfulness to prevent hallucinations
- Generates pass/fail report

### 3. Test End-to-End with Optimized Config

```powershell
# Run full risk analysis with fast model
python scripts/run_memo.py --ticker AAPL

# Check the generated memo
ls outputs/AAPL_*_memo.md
```

### 4. Compare Models

```powershell
# Test with specific model
$env:DEFAULT_MODEL="llama3"
python scripts/run_memo.py --ticker TSLA

# Reset to default
Remove-Item Env:\DEFAULT_MODEL
```

---

## 🎯 Optimization Recommendations

### For Chat API (Streamlit)

**Current Issue:** Chat responses >60 seconds

**Solution Applied:**
1. ✅ Changed default to `llama3.2-1b` (fastest)
2. ✅ Reduced timeout in config for 1B model (60s vs 600s)
3. ⏳ Consider implementing streaming responses (future)

**Expected Improvement:** 60s → 15-25s average

### For Batch Analysis

**Recommendation:**
- Use `risk-analyst` fine-tuned model for best quality
- Set via environment variable:
  ```powershell
  $env:DEFAULT_MODEL="risk-analyst"
  python scripts/run_memo.py --ticker MSFT
  ```

### For Production

**Multi-Model Strategy:**
1. **Real-time Chat:** `llama3.2-1b` (fast, good enough)
2. **Risk Analysis:** `risk-analyst` (fine-tuned, high quality)
3. **Report Generation:** `llama3` or cloud model (highest quality)

---

## 📈 Monitoring Recommendations

### Key Metrics to Track

1. **Latency:**
   - P50, P95, P99 response times
   - Alert if P95 > 30s for chat
   - Alert if P95 > 90s for analysis

2. **Quality:**
   - Faithfulness score (target >80%)
   - Severity calibration accuracy
   - Evidence sufficiency rate

3. **Reliability:**
   - Model availability (fallback frequency)
   - Error rate by model
   - Cache hit rate

### Validation Schedule

- **Daily:** Quick smoke test (1-2 test cases)
- **Weekly:** Full validation suite (5 test cases)
- **Monthly:** Performance benchmark across all models
- **Quarterly:** Update test cases with real-world examples

---

## 🐛 Troubleshooting

### Issue: "All models failed"

**Cause:** Ollama not running or models not pulled

**Solution:**
```powershell
# Check Ollama status
ollama list

# Pull missing models
ollama pull llama3.2:1b
ollama pull llama3:latest

# Restart Ollama
ollama serve
```

---

**Document Version:** 1.0  
**Last Updated:** January 7, 2026  
**Author:** Finance Risk Review Agent Team
