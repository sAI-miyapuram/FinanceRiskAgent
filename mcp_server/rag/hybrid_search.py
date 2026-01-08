"""Hybrid search implementation combining semantic and keyword search."""

import numpy as np
from typing import List, Dict, Any, Optional, Set
from rank_bm25 import BM25Okapi
from dataclasses import dataclass

@dataclass
class SearchResult:
    chunk_id: str
    text: str
    score: float
    source: str  # "semantic", "keyword", "hybrid"
    metadata: Dict[str, Any]

class HybridSearcher:
    """Combines vector search with BM25 keyword search using RRF."""
    
    def __init__(self):
        self.bm25 = None
        self.corpus_chunks = []
        self.chunk_ids = []
        
    def index_chunks(self, chunks: List[Dict[str, Any]]):
        """Index chunks for BM25 search."""
        self.corpus_chunks = chunks
        self.chunk_ids = [c["chunk_id"] for c in chunks]
        
        # Tokenize texts for BM25
        tokenized_corpus = [c["text"].lower().split() for c in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)
        
    def keyword_search(self, query: str, k: int = 10) -> List[SearchResult]:
        """Perform BM25 keyword search."""
        if not self.bm25:
            return []
            
        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)
        
        # Get top k indices
        top_n = np.argsort(scores)[::-1][:k]
        
        results = []
        for idx in top_n:
            if scores[idx] > 0:  # Only include positive matches
                chunk = self.corpus_chunks[idx]
                results.append(SearchResult(
                    chunk_id=chunk["chunk_id"],
                    text=chunk["text"],
                    score=float(scores[idx]),
                    source="keyword",
                    metadata=chunk.get("metadata", {})
                ))
                
        return results

    def reciprocal_rank_fusion(
        self,
        semantic_results: List[Dict[str, Any]],
        keyword_results: List[SearchResult],
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Combine results using Reciprocal Rank Fusion (RRF).
        Score = 1 / (k + rank)
        """
        # Map chunk_id to accumulated score
        chunk_scores: Dict[str, float] = {}
        chunk_data: Dict[str, Dict[str, Any]] = {}
        
        # Process semantic results
        for rank, item in enumerate(semantic_results):
            cid = item["chunk_id"]
            chunk_scores[cid] = chunk_scores.get(cid, 0.0) + (1 / (k + rank + 1))
            if cid not in chunk_data:
                chunk_data[cid] = {
                    "chunk_id": cid,
                    "text": item.get("text", ""),
                    "metadata": item.get("metadata", {}),
                    "sources": ["semantic"]
                }
            else:
                chunk_data[cid]["sources"].append("semantic")

        # Process keyword results
        for rank, item in enumerate(keyword_results):
            cid = item.chunk_id
            chunk_scores[cid] = chunk_scores.get(cid, 0.0) + (1 / (k + rank + 1))
            if cid not in chunk_data:
                chunk_data[cid] = {
                    "chunk_id": cid,
                    "text": item.text,
                    "metadata": item.metadata,
                    "sources": ["keyword"]
                }
            else:
                chunk_data[cid]["sources"].append("keyword")
                
        # Sort by final score
        sorted_chunks = sorted(
            chunk_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # Format final results
        final_results = []
        for cid, score in sorted_chunks:
            data = chunk_data[cid]
            final_results.append({
                "chunk_id": cid,
                "text": data["text"],
                "score": score,
                "distance": 1.0 - score,  # Convert RRF score to distance-like metric
                "metadata": data["metadata"],
                "sources": list(set(data["sources"]))
            })
            
        return final_results
