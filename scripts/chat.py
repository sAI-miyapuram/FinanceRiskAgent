"""Interactive Conversational Q&A interface for Finance Risk Review Agent."""

import argparse
import asyncio
import sys
import os
from typing import List, Dict, Any
from datetime import datetime

# Add project root to path
sys.path.append(os.getcwd())

from mcp_server.config import settings
from mcp_server.agents.chat import ChatAgent

async def interactive_session(ticker: str):
    print("="*60)
    print(f"💬 Finance Risk Agent - Interactive Mode ({ticker})")
    print("="*60)
    print("Type 'exit' to quit, 'clear' to reset context.\n")
    
    agent = ChatAgent(ticker)
    
    while True:
        try:
            query = input(f"\n[{ticker}] > ").strip()
            if not query:
                continue
                
            if query.lower() in ['exit', 'quit']:
                break
                
            if query.lower() == 'clear':
                agent.history = []
                print("Context cleared.")
                continue
                
            answer = await agent.process_query(query)
            print("\n" + "-"*60)
            print(f"🤖 Agent:\n{answer}")
            print("-" * 60)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Interactive Chat for Risk Analysis")
    parser.add_argument("--ticker", type=str, required=True, help="Ticker symbol (e.g., AAPL)")
    args = parser.parse_args()
    
    try:
        asyncio.run(interactive_session(args.ticker))
    except KeyboardInterrupt:
        print("\nSession ended.")
