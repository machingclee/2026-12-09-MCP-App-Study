"""End-to-end stdio smoke test for Step 1 barebone MCP App server."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run_smoke_test() -> None:
    server_script = Path(__file__).resolve().parent / "server.py"
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_script), "--transport", "stdio"],
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_res = await session.list_tools()
            tool = next(t for t in tools_res.tools if t.name == "search_stations")
            resource_uri = (tool.meta or {}).get("ui", {}).get("resourceUri")
            assert resource_uri == "ui://hkev-demo/station-explorer.html", f"Unexpected meta: {tool.meta}"
            print(f"[OK] tools/list -> search_stations links to {resource_uri}")

            call_res = await session.call_tool("search_stations", {"query": "OCPP"})
            assert call_res.structuredContent is not None
            stations = call_res.structuredContent["stations"]
            assert len(stations) >= 2
            print(f"[OK] tools/call -> returned {len(stations)} stations in structuredContent")

            res_read = await session.read_resource(resource_uri)
            item = res_read.contents[0]
            assert item.mimeType == "text/html;profile=mcp-app", f"Unexpected MIME: {item.mimeType}"
            assert "<div id=\"root\">" in item.text and "<script" in item.text
            print(f"[OK] resources/read -> {len(item.text):,} bytes HTML ({item.mimeType})")


if __name__ == "__main__":
    asyncio.run(run_smoke_test())
