"""MCP client pool — manages connections to multiple MCP servers."""

from __future__ import annotations

import json
import sys
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable

SERVER_CONFIGS = {
    "mining-news-mcp": StdioServerParameters(
        command=PYTHON,
        args=["-m", "mcp_servers.mining_news_mcp.server"],
        cwd=str(ROOT),
    ),
    "mineral-pdf-mcp": StdioServerParameters(
        command=PYTHON,
        args=["-m", "mcp_servers.mineral_pdf_mcp.server"],
        cwd=str(ROOT),
    ),
    "lme-price-mcp": StdioServerParameters(
        command=PYTHON,
        args=["-m", "mcp_servers.lme_price_mcp.server"],
        cwd=str(ROOT),
    ),
}


class MCPClientPool:
    """Connect to all MCP servers via stdio and expose unified tool calls."""

    def __init__(self) -> None:
        self._stack = AsyncExitStack()
        self.sessions: dict[str, ClientSession] = {}

    async def __aenter__(self) -> MCPClientPool:
        for name, params in SERVER_CONFIGS.items():
            read, write = await self._stack.enter_async_context(stdio_client(params))
            session = await self._stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            self.sessions[name] = session
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self._stack.aclose()

    async def list_all_tools(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for name, session in self.sessions.items():
            tools = await session.list_tools()
            out[name] = [t.name for t in tools.tools]
        return out

    async def call(self, server: str, tool: str, arguments: dict[str, Any] | None = None) -> Any:
        if server not in self.sessions:
            raise KeyError(f"Unknown MCP server: {server}")
        result = await self.sessions[server].call_tool(tool, arguments or {})
        if not result.content:
            return None
        text_parts = [c.text for c in result.content if hasattr(c, "text") and c.text]
        raw = "\n".join(text_parts)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
