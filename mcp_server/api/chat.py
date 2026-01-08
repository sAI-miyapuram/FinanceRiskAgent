"""FastAPI Router for Chat Agent."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from ..agents.chat import ChatAgent

router = APIRouter()

class ChatRequest(BaseModel):
    ticker: str
    query: str
    history: Optional[List[Dict[str, str]]] = []

class ChatResponse(BaseModel):
    answer: str
    history: List[Dict[str, str]]

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Process a chat message using the RAG+LLM agent.
    
    - **ticker**: Stock ticker symbol (e.g., AAPL)
    - **query**: User question
    - **history**: Previous conversation turns [{"user": "...", "assistant": "..."}]
    """
    try:
        agent = ChatAgent(ticker=request.ticker, history=request.history)
        answer = await agent.process_query(request.query)
        
        return ChatResponse(
            answer=answer, 
            history=agent.history
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
