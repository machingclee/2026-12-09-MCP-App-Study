"""AgentCore MCP runtime (port 8000): exposes the shared MCP App to coding agents."""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent

from tools.station_data import (
    APP_MIME_TYPE,
    APP_URI,
    get_station_detail_data,
    search_stations_data,
    toggle_station_bookmark_data,
)

APP_HTML_PATH = Path(__file__).resolve().parent / "ui_dist" / "station_explorer.html"

# AgentCore Runtime forwards MCP traffic to 0.0.0.0:8000/mcp, so stay stateless.
mcp = FastMCP("McpAppDemoMcp", host="0.0.0.0", port=8000, stateless_http=True)


@mcp.resource(
    APP_URI,
    name="HKEV Station Explorer",
    description="Single-file React MCP App shared between AgentCore MCP and AG-UI runtimes.",
    mime_type=APP_MIME_TYPE,
    meta={"ui": {"prefersBorder": False}},
)
def station_explorer_html() -> str:
    """Serve the compiled single-file HTML bundle packaged inside the CodeZip."""
    return APP_HTML_PATH.read_text(encoding="utf-8")


@mcp.tool(
    title="Search EV Charging Stations",
    meta={
        "ui": {"resourceUri": APP_URI},
        "ui/resourceUri": APP_URI,
    },
)
def search_stations(query: str = "") -> CallToolResult:
    """Search HKEV EV charging stations and return both LLM text and structured UI data."""
    structured = search_stations_data(query)
    lines = [f"Found {structured['total_found']} stations for query '{query or 'all'}':"]
    for s in structured["stations"]:
        lines.append(
            f"- {s['name']} ({s['station_id']}): {s['status']}, {s['power_kw']} kW, {s['protocol']}"
        )
    return CallToolResult(
        content=[TextContent(type="text", text="\n".join(lines))],
        structuredContent=structured,
    )


@mcp.tool(
    title="Get Station Diagnostics Detail",
    meta={"ui": {"visibility": ["app"]}},
)
def get_station_detail(station_id: str) -> CallToolResult:
    """App-only tool invoked by the sandboxed iframe on click."""
    payload, is_error = get_station_detail_data(station_id)
    return CallToolResult(
        content=[TextContent(type="text", text=f"Diagnostics for {station_id}")],
        structuredContent=payload,
        isError=is_error,
    )


@mcp.tool(
    title="Toggle Station Bookmark",
    meta={"ui": {"visibility": ["app"]}},
)
def toggle_station_bookmark(station_id: str) -> CallToolResult:
    """App-only tool persisting bookmark state on the server."""
    payload = toggle_station_bookmark_data(station_id)
    return CallToolResult(
        content=[TextContent(type="text", text=f"{station_id} bookmarked={payload['bookmarked']}")],
        structuredContent=payload,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AgentCore MCP runtime.")
    parser.add_argument(
        "--transport",
        choices=["streamable-http", "stdio"],
        default="streamable-http",
        help="Defaults to streamable-http for AgentCore Runtime (port 8000/mcp).",
    )
    args = parser.parse_args()
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
