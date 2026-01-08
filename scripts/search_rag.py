import asyncio
import os
import httpx
from rich import print

MCP_URL = os.getenv("MCP_URL", "http://127.0.0.1:8000")

async def mcp_call(run_id: str, tool: str, args: dict):
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(f"{MCP_URL}/call", json={"run_id": run_id, "tool": tool, "args": args})
        r.raise_for_status()
        return r.json()

async def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--query", required=True)
    p.add_argument("--ticker", default=None)
    p.add_argument("--top_k", type=int, default=6)
    args = p.parse_args()

    run_id = "search_demo"
    resp = await mcp_call(run_id, "rag.search", {"query": args.query, "ticker": args.ticker, "top_k": args.top_k})
    if not resp["ok"]:
        raise RuntimeError(resp["error"])

    for it in resp["result"]["items"]:
        print(f"\n[bold]{it['chunk_id']}[/bold] dist={it['distance']:.4f}")
        print(it["text"][:600])

if __name__ == "__main__":
    asyncio.run(main())
