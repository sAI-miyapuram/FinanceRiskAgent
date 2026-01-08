"""Vision tools for multi-modal financial document analysis."""

import base64
from typing import Dict, Any, List, Optional
from ..llm.providers import get_provider
from ..config import settings

async def analyze_document(
    image_base64: str,
    prompt: str = "Analyze this financial document for risks, potential red flags, or significant trends.",
    model: str = "llama3.2-vision"
) -> Dict[str, Any]:
    """
    Analyze a financial image (chart, table, etc.) using a vision LLM.
    """
    try:
        # Validate base64 (very simple check)
        if not image_base64.startswith("data:image") and len(image_base64) < 100:
            return {"ok": False, "error": "Invalid base64 image data."}

        # Clean base64 if it has data URI prefix
        if "," in image_base64:
            image_base64 = image_base64.split(",")[1]

        provider = get_provider(model, base_url=settings.ollama_url)
        
        system_prompt = "You are an expert Financial Analyst with vision capabilities. Analyze images of SEC filings, charts, and financial tables with extreme precision."
        
        response = await provider.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            images=[image_base64],
            temperature=0.1
        )
        
        return {
            "ok": True,
            "analysis": response.content,
            "model": response.model,
            "latency_ms": response.latency_ms
        }
        
    except Exception as e:
        return {"ok": False, "error": str(e)}
