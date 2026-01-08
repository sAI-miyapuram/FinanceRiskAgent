import pytest
import httpx
import time

BASE_URL = "http://127.0.0.1:8000"

@pytest.fixture
def client():
    return httpx.Client(base_url=BASE_URL, timeout=300.0)

def test_health_check(client):
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data

def test_list_tools(client):
    """Test listing available tools."""
    response = client.get("/tools")
    assert response.status_code == 200
    tools = response.json()
    assert isinstance(tools, list)
    assert len(tools) > 0
    # Check for some essential tools
    tool_names = [t["name"] for t in tools]
    assert "rag.search" in tool_names
    assert "risk.analyze" in tool_names

def test_chat_single_query(client):
    """Test a single chat query."""
    payload = {
        "ticker": "AAPL",
        "query": "What are the main risks for Apple?",
        "history": []
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "history" in data
    assert len(data["history"]) == 1
    assert data["history"][0]["user"] == payload["query"]

def test_chat_with_history(client):
    """Test chat follow-up with history."""
    # Turn 1
    payload1 = {
        "ticker": "AAPL",
        "query": "What is the company's ticker?",
        "history": []
    }
    response1 = client.post("/api/chat", json=payload1)
    assert response1.status_code == 200
    history = response1.json()["history"]
    
    # Turn 2
    payload2 = {
        "ticker": "AAPL",
        "query": "Can you elaborate on its legal risks?",
        "history": history
    }
    response2 = client.post("/api/chat", json=payload2)
    assert response2.status_code == 200
    data2 = response2.json()
    assert "answer" in data2
    assert len(data2["history"]) == 2
    assert data2["history"][1]["user"] == payload2["query"]

def test_chat_invalid_ticker(client):
    """Test chat with an invalid ticker (should stay silent or handle gracefully)."""
    # Note: The agent might still try to answer if RAG returns nothing, 
    # but we want to see it doesn't crash.
    payload = {
        "ticker": "NONEXISTENT_TICKER_123",
        "query": "What are the risks?",
        "history": []
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200 # Should still be 200 but maybe say "no evidence"
    data = response.json()
    assert "answer" in data
