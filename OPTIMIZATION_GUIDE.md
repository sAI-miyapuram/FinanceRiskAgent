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

### Issue: "Transformers model not found"

**Cause:** Fine-tuned model not trained/exported

**Solution:**
```powershell
# Check if exports exist
ls finetune/exports/

# If missing, train the model
python finetune/train_lora_stable.py

# Or disable fine-tuned model
$env:DEFAULT_MODEL="llama3.2-1b"
```

### Issue: Slow performance even with 1B model

**Possible Causes:**
1. CPU-only inference (no GPU acceleration)
2. Model not preloaded
3. Large context windows

**Solutions:**
```powershell
# Preload model
ollama run llama3.2:1b "test"

# Check GPU availability (if you have one)
ollama ps

# Reduce context window in prompts (keep <4000 tokens)
```

### Issue: Low validation scores

**If severity calibration is poor:**
- Review and strengthen system prompts
- Add more few-shot examples
- Consider fine-tuning with calibrated dataset

**If faithfulness is low:**
- Increase evidence chunks in prompts (current: 10)
- Strengthen "do not hallucinate" instructions
- Use smaller, more focused chunks

---

## 📚 Configuration Reference

### Environment Variables

```powershell
# Set default model
$env:DEFAULT_MODEL="llama3.2-1b"

# Set Ollama URL
$env:OLLAMA_BASE_URL="http://localhost:11434"

# Enable ensemble mode (slower but higher quality)
$env:USE_ENSEMBLE="true"

# Custom fine-tuned model path
$env:FINETUNED_MODEL_PATH="C:\path\to\model"
```

### Model Configurations (model_config.py)

| Model | Provider | Context Window | Timeout | Best For |
|-------|----------|----------------|---------|----------|
| llama3.2-1b | ollama | 8192 | 60s | Chat, real-time |
| llama3 | ollama | 8192 | 600s | General analysis |
| gpt-oss:20b | ollama | 8192 | 600s | Batch processing |
| gemma3:27b | ollama | 8192 | 600s | Deep analysis |
| risk-analyst | transformers | 4096 | 600s | Fine-tuned tasks |

---

## 🎓 Best Practices

### 1. Development Workflow

```
1. Edit code
2. Run optimize_llm.py → ensure models work
3. Run validate_analyst.py → ensure quality maintained
4. Run test_e2e.py → ensure integration works
5. Test in Streamlit UI → ensure UX acceptable
6. Deploy
```

### 2. Model Selection Logic

```python
# For interactive chat
if user_facing_realtime:
    use_model("llama3.2-1b")  # Fast

# For risk analysis
elif batch_processing:
    use_model("risk-analyst")  # Fine-tuned

# For report generation
elif generating_memo:
    use_model("llama3")  # Balanced
```

### 3. Prompt Engineering

**Example of optimized prompt:**
```python
system_prompt = """You are a ruthless Risk Auditor at a major hedge fund. 
Your job is to find the threats that others miss. 
Do not be soft. If a risk is dangerous, call it HIGH or CRITICAL. 
Avoid 'medium' unless the threat is truly insignificant.

CRITICAL: Always cite specific evidence chunks."""

prompt = f"""Analyze the following SEC filing evidence for '{risk_type}' risk.
Evidence (with chunk IDs):
{excerpts_text}

Provide your assessment in JSON format:
{{"severity": "low/medium/high/critical", "summary": "1-2 sentences", "reasoning": "detailed justification"}}

Respond ONLY with the JSON."""
```

---

## 📊 Results & Metrics

### Baseline (Before Optimization)

- Chat API: >60s average
- Success Rate: ~70%
- Quality Score: Variable

### Target (After Optimization)

- Chat API: <30s average (50% improvement)
- Success Rate: >90%
- Quality Score: >80%
- Faithfulness: >85%

### How to Verify Improvements

```powershell
# Benchmark before
git checkout main  # or previous commit
python scripts/optimize_llm.py > before.txt

# Benchmark after
git checkout HEAD  # current optimizations
python scripts/optimize_llm.py > after.txt

# Compare
Compare-Object (Get-Content before.txt) (Get-Content after.txt)
```

---

## 🚀 Next Steps

### Immediate (This Session)
- [x] Run `optimize_llm.py` to benchmark current setup
- [x] Run `validate_analyst.py` to establish quality baseline
- [ ] Review results and adjust thresholds if needed
- [ ] Test in Streamlit UI to verify chat performance

### Short-Term (Next Week)
- [ ] Add more test cases based on real TSLA/AAPL analysis
- [ ] Implement response streaming for better UX
- [ ] Create performance dashboard (Grafana)
- [ ] Set up automated validation in CI/CD

### Long-Term (Next Month)
- [ ] Fine-tune llama3.2-1b specifically for risk analysis
- [ ] Implement ensemble voting for critical decisions
- [ ] Add model performance A/B testing
- [ ] Create model selection API endpoint

---

**Document Version:** 1.0  
**Last Updated:** January 7, 2026  
**Author:** Finance Risk Review Agent Team
