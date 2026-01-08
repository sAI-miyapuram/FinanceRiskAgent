"""News tools using yfinance."""

import yfinance as yf
from typing import Dict, Any, List
from datetime import datetime

def get_ticker_news(ticker: str, limit: int = 5) -> Dict[str, Any]:
    """Get recent news for a specific ticker."""
    try:
        t = yf.Ticker(ticker)
        # Try both news attribute and get_news() method
        news_items = getattr(t, "news", [])
        if not news_items and hasattr(t, "get_news"):
            news_items = t.get_news()
        
        if not news_items:
            return {"ok": True, "result": {"ticker": ticker, "news": []}}
            
        processed_news = []
        for item in news_items[:limit]:
            processed_news.append({
                "uuid": item.get("uuid"),
                "title": item.get("title"),
                "publisher": item.get("publisher"),
                "link": item.get("link"),
                "provider_publish_time": item.get("providerPublishTime"),
                "date": datetime.fromtimestamp(item.get("providerPublishTime")).strftime("%Y-%m-%d %H:%M:%S") if item.get("providerPublishTime") else None,
                "type": item.get("type")
            })
            
        return {
            "ticker": ticker,
            "news": processed_news
        }
    except Exception as e:
        raise e
