"""End-to-end stdio smoke test for Step 2 (app-only tools + server-side state)."""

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
            tools_by_name = {t.name: t for t in tools_res.tools}

            search_tool = tools_by_name["search_stations"]
            resource_uri = (search_tool.meta or {}).get("ui", {}).get("resourceUri")
            assert resource_uri == "ui://hkev-demo/station-explorer.html"
            print(f"[OK] tools/list -> search_stations links to {resource_uri}")

            for app_only_name in ("get_station_detail", "toggle_station_bookmark"):
                vis = (tools_by_name[app_only_name].meta or {}).get("ui", {}).get("visibility")
                assert vis == ["app"], f"Expected visibility=['app'] for {app_only_name}, got {vis}"
                print(f"[OK] tools/list -> {app_only_name} has visibility={vis}")

            detail_res = await session.call_tool("get_station_detail", {"station_id": "HKEV-KLN-001"})
            assert "Diagnostic Notes" in detail_res.structuredContent["detail_markdown"]
            print("[OK] tools/call -> get_station_detail returned full diagnostic markdown")

            bm_res = await session.call_tool("toggle_station_bookmark", {"station_id": "HKEV-KLN-001"})
            assert bm_res.structuredContent["bookmarked"] is True
            print("[OK] tools/call -> toggle_station_bookmark toggled bookmarked=True")

            search_res = await session.call_tool("search_stations", {"query": "Kowloon"})
            assert search_res.structuredContent["stations"][0]["bookmarked"] is True
            print("[OK] tools/call -> search_stations reflected server-persisted bookmark")

            res_read = await session.read_resource(resource_uri)
            item = res_read.contents[0]
            assert item.mimeType == "text/html;profile=mcp-app"
            print(f"[OK] resources/read -> {len(item.text):,} bytes HTML ({item.mimeType})")


if __name__ == "__main__":
    asyncio.run(run_smoke_test())
