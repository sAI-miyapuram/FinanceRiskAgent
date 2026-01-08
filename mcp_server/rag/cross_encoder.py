"""Cross-Encoder based reranker for ultra-fast relevance scoring."""

from typing import List, Dict, Any
from sentence_transformers import CrossEncoder
import asyncio
from concurrent.futures import ThreadPoolExecutor

class CrossEncoderReranker:
    """Reranks search results using a Cross-Encoder model."""
    
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        # Load model on init (cpu/gpu auto-detection)
        print(f"Loading CrossEncoder: {model_name}...")
        self.model = CrossEncoder(model_name)
        self.executor = ThreadPoolExecutor(max_workers=1)
        
    async def rerank(self, query: str, items: List[Dict[str, Any]], top_k: int = 8) -> List[Dict[str, Any]]:
        """
        Rerank items using Cross-Encoder scoring.
        Items must contain 'text'.
        """
        if not items:
            return []
            
        # Prepare pairs for scoring: [(query, text1), (query, text2), ...]
        pairs = [[query, item["text"][:1000]] for item in items]
        
        # Run inference in thread pool to avoid blocking async loop
        # (Cross-Encoder is CPU/GPU bound blocking operation)
        loop = asyncio.get_running_loop()
        scores = await loop.run_in_executor(
            self.executor, 
            self.model.predict, 
            pairs
        )
        
        # Assign scores
        scored_items = []
        for idx, score in enumerate(scores):
            item = items[idx]
            # Convert numpy float to standard float
            item["rerank_score"] = float(score)
            scored_items.append(item)
            
        # Sort by score (descending)
        scored_items.sort(key=lambda x: x["rerank_score"], reverse=True)
        
        return scored_items[:top_k]
