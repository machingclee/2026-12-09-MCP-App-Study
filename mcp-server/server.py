"""Step 1: Barebone local Python FastMCP server exposing an MCP App."""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent

from data import query_stations

APP_URI = "ui://hkev-demo/station-explorer.html"
APP_MIME_TYPE = "text/html;profile=mcp-app"
APP_HTML_PATH = Path(__file__).resolve().parent / "ui_dist" / "station_explorer.html"

mcp = FastMCP("hkev-station-demo", host="127.0.0.1", port=8000, stateless_http=True)


@mcp.resource(
    APP_URI,
    name="HKEV Station Explorer",
    description="Single-file React MCP App displaying EV charger stations.",
    mime_type=APP_MIME_TYPE,
    meta={"ui": {"prefersBorder": False}},
)
def station_explorer_html() -> str:
    """Return the compiled single-file HTML bundle for the MCP App."""
    return APP_HTML_PATH.read_text(encoding="utf-8")


@mcp.tool(
    title="Search EV Charging Stations",
    meta={
        "ui": {"resourceUri": APP_URI},
        "ui/resourceUri": APP_URI,
    },
)
def search_stations(query: str = "") -> CallToolResult:
    """Search HKEV EV charging stations by district, protocol, status, or power."""
    stations = query_stations(query)
    summaries = [
        {k: v for k, v in station.items() if k != "detail_markdown"}
        for station in stations
    ]
    structured = {
        "query": query,
        "total_found": len(summaries),
        "stations": summaries,
    }
    lines = [f"Found {len(summaries)} EV charging stations for query '{query or 'all'}':"]
    for s in summaries:
        lines.append(
            f"- {s['name']} ({s['station_id']}): {s['status']}, {s['power_kw']} kW, {s['protocol']}"
        )

    return CallToolResult(
        content=[TextContent(type="text", text="\n".join(lines))],
        structuredContent=structured,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the barebone MCP App server.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="Transport protocol (stdio for local coding agents, streamable-http for HTTP clients).",
    )
    args = parser.parse_args()
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
