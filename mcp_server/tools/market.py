"""Market data tools using yfinance."""

import yfinance as yf
from typing import Dict, Any, List

def get_ticker_info(ticker: str) -> Dict[str, Any]:
    """Get basic info and key statistics for a ticker."""
    try:
        t = yf.Ticker(ticker)
        info = getattr(t, "info", {})
        if not info and hasattr(t, "get_info"):
            info = t.get_info()
            
        print(f"DEBUG: Ticker info keys: {list(info.keys())[:10]}")
        
        # Extract subset of useful info to avoid massive payloads
        keys = [
            "currentPrice", "marketCap", "totalRevenue", "trailingPE", 
            "beta", "dividendYield", "profitMargins", "debtToEquity",
            "returnOnEquity", "freeCashflow", "operatingCashflow"
        ]
        
        result = {k: info.get(k) for k in keys if k in info}
        
        # Fallback to fast_info for critical fields if missing in info
        if "currentPrice" not in result or result["currentPrice"] is None:
            try:
                # fast_info attributes are accessed directly
                result["currentPrice"] = t.fast_info.last_price
                result["marketCap"] = t.fast_info.market_cap
            except Exception as e:
                print(f"DEBUG: Fast info failed: {str(e)}")
        result["ticker"] = ticker
        result["currency"] = info.get("currency", "USD")
        
        return result
    except Exception as e:
        raise e

def get_price_history(ticker: str, period: str = "3mo") -> Dict[str, Any]:
    """Get historical price data."""
    try:
        t = yf.Ticker(ticker)
        df = t.history(period=period)
        
        if df.empty:
            return {"ok": False, "error": f"No data found for {ticker}"}
            
        # Convert to list of records
        history = []
        for index, row in df.iterrows():
            history.append({
                "date": index.strftime("%Y-%m-%d"),
                "close": round(row["Close"], 2),
                "volume": int(row["Volume"])
            })
            
        return {
            "ticker": ticker,
            "period": period,
            "history": history[-30:] # Last 30 days for brevity
        }
    except Exception as e:
        raise e

def get_financials(ticker: str) -> Dict[str, Any]:
    """Get annual and quarterly financials."""
    try:
        t = yf.Ticker(ticker)
        
        # Quarterly financials
        q_fin = t.quarterly_financials
        q_data = {}
        if not q_fin.empty:
            # Take last 4 quarters
            for col in q_fin.columns[:4]:
                date_str = col.strftime("%Y-%m-%d")
                q_data[date_str] = q_fin[col].to_dict()
                
        return {
            "ticker": ticker,
            "quarterly_financials": q_data
        }
    except Exception as e:
        raise e
