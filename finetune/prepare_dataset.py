"""Dataset preparation for LLM fine-tuning via synthetic data distillation."""

import os
import json
import asyncio
import httpx
from pathlib import Path
from typing import List, Dict, Any
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from mcp_server.llm.providers import get_provider
from mcp_server.llm.model_config import MODEL_CONFIGS

# Configure training data constants
PARSED_DIR = Path("data/parsed")
OUTPUT_FILE = Path("finetune/data/risk_analysis_train.jsonl")
TEACHER_MODEL = "llama3"  # Use the larger model as a teacher

RISK_TOPICS = [
    {"name": "Legal & Litigation", "keywords": ["litigation", "lawsuit", "legal proceedings", "settlement", "dispute"]},
    {"name": "Liquidity & Capital", "keywords": ["cash flow", "liquidity", "working capital", "debt", "repayment"]},
    {"name": "Macroeconomic", "keywords": ["inflation", "recession", "economic conditions", "interest rates", "currency"]},
    {"name": "Supply Chain", "keywords": ["suppliers", "manufacturing", "logistics", "shortage", "inventory"]},
    {"name": "Cybersecurity", "keywords": ["cybersecurity", "data breach", "information technology", "hacking", "encryption"]},
    {"name": "Competition & Pricing", "keywords": ["competitors", "market share", "pricing pressure", "competitive landscape", "rivalry"]},
    {"name": "Regulatory & Compliance", "keywords": ["regulation", "compliance", "government oversight", "fines", "policy changes"]}
]

SYSTEM_PROMPT = """You are a Senior Financial Risk Analyst. 
Your task is to analyze raw evidence from an SEC filing and provide a structured risk assessment.
Format your response as a professional JSON object with these keys:
- severity: (low, medium, high, critical)
- summary: A concise 1-sentence summary of the risk
- reasoning: A detailed explanation of why this is a risk based ONLY on the evidence
- confidence: A value from 0.0 to 1.0

Be objective, technical, and precise."""

async def generate_assessment(provider: Any, evidence_text: str, topic_name: str) -> str:
    """Generate a high-quality assessment for a chunk of evidence."""
    prompt = f"Analyze the following evidence from an SEC filing regarding '{topic_name}' risks:\n\n{evidence_text}\n\nProvide the assessment in JSON format."
    
    try:
        response = await provider.generate(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            temperature=0.3
        )
        return response.content
    except Exception as e:
        print(f"Error generating assessment: {e}")
        return None

def extract_relevant_chunks(parsed_file: Path) -> List[Dict[str, Any]]:
    """Extract chunks from parsed JSON with robust line merging."""
    try:
        with open(parsed_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            raw_text = data.get("text", "")
            
            # Merge lines that are too short into coherent blocks
            lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
            blocks = []
            current_block = []
            current_length = 0
            
            for line in lines:
                current_block.append(line)
                current_length += len(line)
                if current_length > 1000: # Target block size
                    blocks.append(" ".join(current_block))
                    current_block = []
                    current_length = 0
            if current_block:
                blocks.append(" ".join(current_block))
            
            samples = []
            for topic in RISK_TOPICS:
                topic_samples = []
                for b in blocks:
                    # Look for keywords in context
                    if any(kw.lower() in b.lower() for kw in topic["keywords"]):
                        # Ensure it's not just metadata/tags
                        if len(b) > 400 and ":" not in b[:50]: # Simple heuristic to skip tags
                            topic_samples.append({
                                "topic": topic["name"],
                                "text": b[:2000] # Cap size
                            })
                
                # Take up to 5 samples per topic for better coverage
                samples.extend(topic_samples[:5])
            
            return samples
    except Exception as e:
        print(f"Error processing {parsed_file}: {e}")
        return []

async def main():
    print(f"🚀 Starting dataset preparation using {TEACHER_MODEL}...")
    
    if TEACHER_MODEL not in MODEL_CONFIGS:
        print(f"❌ Teacher model {TEACHER_MODEL} not configured. Check model_config.py")
        return

    provider = get_provider(TEACHER_MODEL)
    
    parsed_files = list(PARSED_DIR.glob("*.json"))
    if not parsed_files:
        print("❌ No parsed files found in data/parsed/")
        return
        
    all_training_data = []
    
    # Write incrementally to JSONL
    print(f"💾 Saving samples to {OUTPUT_FILE}...")
    
    with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
        for pf in parsed_files:
            print(f"  🔍 Processing {pf.name}...")
            samples = extract_relevant_chunks(pf)
            
            for i, sample in enumerate(samples):
                print(f"    🧠 ({i+1}/{len(samples)}) Generating assessment for {sample['topic']}...")
                assessment = await generate_assessment(provider, sample['text'], sample['topic'])
                
                if assessment:
                    try:
                        # Clean up code blocks if model included them
                        if "```json" in assessment:
                            assessment = assessment.split("```json")[1].split("```")[0].strip()
                        elif "```" in assessment:
                            assessment = assessment.split("```")[1].split("```")[0].strip()
                        
                        json.loads(assessment) # Validate
                        training_entry = {
                            "instruction": f"Analyze the financial risks in the provided SEC evidence for {sample['topic']}.",
                            "input": sample['text'],
                            "output": assessment
                        }
                        f.write(json.dumps(training_entry) + "\n")
                        f.flush() # Force write to disk
                        print(f"      ✅ Saved.")
                    except:
                        print(f"      ⚠️ Invalid JSON generated, skipping.")
            
    print("✅ Dataset preparation complete!")

if __name__ == "__main__":
    asyncio.run(main())
