"""LLM-based reranking for RAG results."""

from typing import List, Dict, Any, Tuple
from ..llm.providers import get_provider, LLMResponse
from ..config import settings
import json
import asyncio
import re

class LLMReranker:
    """Reranks search results using an LLM to score relevance."""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.ollama_model
        self.provider = get_provider(self.model_name.replace(":latest", ""))
        
    async def rerank(self, query: str, items: List[Dict[str, Any]], top_k: int = 8) -> List[Dict[str, Any]]:
        """
        Rerank items using LLM scoring.
        Items must contain 'text' and 'chunk_id'.
        """
        if not items:
            return []
            
        scored_items = []
        
        # Batch processing loop can be added here if needed, 
        # but for simplicity and context window limits, we process individually or in small batches
        
        system_prompt = """You are an expert relevance evaluator. 
Rate the relevance of the following text chunk to the query on a scale of 0 to 10.
0 = Irrelevant
5 = Partially relevant
10 = Highly relevant / Direct answer

Respond ONLY with a JSON object: {"score": <number>, "reason": "<brief_reason>"}"""

        # Prepare tasks for parallel execution
        tasks = []
        for item in items:
            prompt = f"""Query: {query}
            
Text Chunk:
{item['text'][:1000]}

Rate relevance (0-10):"""
            tasks.append(self.provider.generate(prompt, system_prompt, temperature=0.0))
            
        # Execute all LLM calls in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for idx, response in enumerate(results):
            item = items[idx]
            score = 0
            
            if isinstance(response, Exception):
                print(f"Reranking item error: {response}")
                item["rerank_score"] = 0
            else:
                try:
                    if "{" in response.content:
                        try:
                            # Try parsing JSON if model output structured
                            str_content = response.content[response.content.find("{"):response.content.rfind("}")+1]
                            data = json.loads(str_content)
                            score = float(data.get("score", 0))
                        except:
                            pass
                    
                    if score == 0:
                        # Fallback regex parsing
                        match = re.search(r'\b([0-9]|10)\b', response.content)
                        if match:
                            score = float(match.group(1))
                            
                except Exception as e:
                    print(f"Score parsing error: {e}")
                    
                item["rerank_score"] = score
                
            scored_items.append(item)
                
        # Sort by new score
        scored_items.sort(key=lambda x: x["rerank_score"], reverse=True)
        
        return scored_items[:top_k]
