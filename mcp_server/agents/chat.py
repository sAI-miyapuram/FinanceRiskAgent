"""Chat Agent logic for interactive risk analysis."""

from typing import List, Dict, Any
from ..config import settings
from ..tools.rag import rag_search_async
from ..tools.risk import llm_analyze_async

class ChatAgent:
    def __init__(self, ticker: str, history: List[Dict[str, str]] = None):
        self.ticker = ticker.upper()
        self.history = history or []
        
    async def process_query(self, query: str) -> str:
        """Process natural language query using RAG + LLM."""
        
        # 1. Check for context/follow-up
        context_prompt = ""
        if self.history:
            # Include last 3 turns
            history_text = "\n".join([f"User: {h.get('user')}\nAssistant: {h.get('assistant')}" for h in self.history[-3:]])
            context_prompt = f"\nFor context, here is the recent conversation:\n{history_text}\n"
        
        # 2. Search for evidence
        # Check if query implies comparison or simple fact retrieval
        search_mode = "rerank" if "compare" in query.lower() or "risk" in query.lower() else "hybrid"
        
        try:
            # We assume we are in an async loop
            rag_result = await rag_search_async(
                query, 
                ticker=self.ticker, 
                top_k=5, 
                search_mode=search_mode
            )
            evidence_items = rag_result.get("items", [])
        except Exception as e:
            print(f"Chat Search Error: {e}")
            evidence_items = []
            
        # Format evidence
        evidence_text = ""
        if evidence_items:
            evidence_text = "\nRelevant SEC filing excerpts:\n"
            for i, item in enumerate(evidence_items):
                score = item.get("rerank_score", item.get("score", 0))
                evidence_text += f"--- Chunk {item['chunk_id']} (Score: {score:.2f}) ---\n{item['text'][:600]}...\n\n"
        else:
            evidence_text = "\nNo specific SEC filing evidence found.\n"
            
        # 3. Generate Answer
        system_prompt = f"""You are a senior financial risk analyst for {self.ticker}. 
Answer the user's question based strictly on the provided SEC filing evidence.
Cite sources using [chunk_id].
If the evidence doesn't answer the question, say so.
Be professional, concise, and objective.
"""
        
        user_prompt = f"""{context_prompt}
User Question: {query}

{evidence_text}

Provide a detailed answer citing the evidence:"""

        response = await llm_analyze_async(user_prompt, system_prompt, use_ensemble=False)
        answer = response.get("content", "Analysis failed.")
        
        # Update history
        self.history.append({"user": query, "assistant": answer})
        
        return answer
