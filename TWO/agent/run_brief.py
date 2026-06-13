"""CLI entry point for 矿权日报 Agent."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.mcp_client_pool import MCPClientPool
from agent.orchestrator import MiningDailyBriefAgent


async def main() -> None:
    parser = argparse.ArgumentParser(description="矿权日报 Agent — MCP orchestrated daily brief")
    parser.add_argument(
        "query",
        nargs="?",
        default="给我生成一份关于 Pilbara 锂矿的今日简报",
        help="Natural language request",
    )
    parser.add_argument("-o", "--output", help="Save Markdown to file")
    parser.add_argument("--list-tools", action="store_true", help="List MCP tools and exit")
    args = parser.parse_args()

    async with MCPClientPool() as pool:
        if args.list_tools:
            tools = await pool.list_all_tools()
            for server, names in tools.items():
                print(f"[{server}] {', '.join(names)}")
            return

        agent = MiningDailyBriefAgent(pool)
        brief = await agent.run(args.query)
        print(brief)

        if args.output:
            out = Path(args.output)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(brief, encoding="utf-8")
            print(f"\nSaved to {out}", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
