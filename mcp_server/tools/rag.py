from typing import Dict, Any, List, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from ..config import settings
from ..rag.hybrid_search import HybridSearcher, SearchResult
from ..rag.reranker import LLMReranker
import asyncio

_hybrid_searcher = HybridSearcher()
_reranker = None  # Lazy init
_index_ticker = None

def _client():
    return chromadb.PersistentClient(
        path=settings.chroma_path,
        settings=ChromaSettings(anonymized_telemetry=False),
    )

def get_collection():
    c = _client()
    return c.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )

def _ensure_index(ticker: str):
    """Ensure BM25 index is built for the specific ticker."""
    global _index_ticker
    if _index_ticker == ticker:
        return
        
    col = get_collection()
    # Fetch all chunks for ticker to build BM25 index
    res = col.get(where={"ticker": ticker.upper()}, include=["documents", "metadatas"])
    
    chunks = []
    if res["ids"]:
        for i in range(len(res["ids"])):
            chunks.append({
                "chunk_id": res["ids"][i],
                "text": res["documents"][i],
                "metadata": res["metadatas"][i]
            })
            
    _hybrid_searcher.index_chunks(chunks)
    _index_ticker = ticker
    print(f"DEBUG: Rebuilt hybrid index for {ticker} with {len(chunks)} chunks")

def rag_upsert_chunks(chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    chunks: [{chunk_id, text, metadata}]
    """
    col = get_collection()
    ids = [c["chunk_id"] for c in chunks]
    docs = [c["text"] for c in chunks]
    metas = [c.get("metadata", {}) for c in chunks]
    col.upsert(ids=ids, documents=docs, metadatas=metas)
    
    # Invalidate index if we updated current ticker
    global _index_ticker
    if metas and _index_ticker == metas[0].get("ticker"):
        _index_ticker = None
        
    return {"upserted": len(ids)}

async def rag_search_async(
    query: str, 
    ticker: str | None = None, 
    top_k: int = 8,
    search_mode: str = "semantic"  # "semantic" or "hybrid"
) -> Dict[str, Any]:
    """Async implementation of RAG search."""
    
    if search_mode in ["hybrid", "rerank"] and ticker:
        _ensure_index(ticker)
        
        # 1. Semantic Search (Vector)
        col = get_collection()
        limit = top_k * 3 if search_mode == "rerank" else top_k * 2
        
        res = col.query(
            query_texts=[query],
            n_results=limit,
            where={"ticker": ticker.upper()},
            include=["documents", "metadatas", "distances"],
        )
        
        semantic_items = []
        for i in range(len(res["ids"][0])):
            semantic_items.append({
                "chunk_id": res["ids"][0][i],
                "distance": res["distances"][0][i],
                "text": res["documents"][0][i],
                "metadata": res["metadatas"][0][i],
            })
            
        # 2. Keyword Search (BM25)
        keyword_items = _hybrid_searcher.keyword_search(query, k=limit)
        
        # 3. Fusion (RRF)
        final_results = _hybrid_searcher.reciprocal_rank_fusion(
            semantic_items, 
            keyword_items, 
            k=60
        )
        
        if search_mode == "rerank":
            # Use Cross-Encoder for speed (Strategy A)
            global _reranker
            if _reranker is None:
                try:
                    from ..rag.cross_encoder import CrossEncoderReranker
                    _reranker = CrossEncoderReranker()
                except ImportError as e:
                    print(f"CrossEncoder error ({e}), falling back to LLM")
                    from ..rag.reranker import LLMReranker
                    _reranker = LLMReranker()
                
            try:
                # This is now truly async (thread pool for model)
                reranked = await _reranker.rerank(query, final_results[:20], top_k=top_k)
            except Exception as e:
                print(f"Reranking error: {e}")
                reranked = final_results[:top_k]
                
            return {
                "query": query,
                "items": reranked,
                "mode": "rerank",
                "original_count": len(final_results)
            }
        
        return {
            "query": query,
            "items": final_results[:top_k],
            "mode": "hybrid",
            "semantic_count": len(semantic_items),
            "keyword_count": len(keyword_items)
        }
        
    else:
        # Standard Semantic Search
        col = get_collection()
        where = {}
        if ticker:
            where["ticker"] = ticker.upper()
        res = col.query(
            query_texts=[query],
            n_results=top_k,
            where=where if where else None,
            include=["documents", "metadatas", "distances"],
        )
        items = []
        for i in range(len(res["ids"][0])):
            items.append({
                "chunk_id": res["ids"][0][i],
                "distance": res["distances"][0][i],
                "text": res["documents"][0][i],
                "metadata": res["metadatas"][0][i],
            })
        return {"query": query, "items": items, "mode": "semantic"}

def rag_search(
    query: str, 
    ticker: str | None = None, 
    top_k: int = 8,
    search_mode: str = "semantic"
) -> Dict[str, Any]:
    """Synchronous wrapper for MCP."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(rag_search_async(query, ticker, top_k, search_mode))
        else:
            return loop.run_until_complete(rag_search_async(query, ticker, top_k, search_mode))
    except RuntimeError:
        return asyncio.run(rag_search_async(query, ticker, top_k, search_mode))
