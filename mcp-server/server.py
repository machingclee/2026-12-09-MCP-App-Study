"""Step 2: Local Python FastMCP server with app-only tools and server-side state."""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent

from data import STATIONS, query_stations

APP_URI = "ui://hkev-demo/station-explorer.html"
APP_MIME_TYPE = "text/html;profile=mcp-app"
APP_HTML_PATH = Path(__file__).resolve().parent / "ui_dist" / "station_explorer.html"

# Server-side state replaces browser localStorage, which is unavailable or discarded in sandboxed iframes.
BOOKMARKED_IDS: set[str] = set()

mcp = FastMCP("hkev-station-demo", host="127.0.0.1", port=8000, stateless_http=True)


@mcp.resource(
    APP_URI,
    name="HKEV Station Explorer",
    description="Interactive React MCP App displaying EV charger stations with diagnostics and bookmarking.",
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
        {
            **{k: v for k, v in station.items() if k != "detail_markdown"},
            "bookmarked": station["station_id"] in BOOKMARKED_IDS,
        }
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


@mcp.tool(
    title="Get Station Diagnostics Detail",
    meta={"ui": {"visibility": ["app"]}},
)
def get_station_detail(station_id: str) -> CallToolResult:
    """App-only tool: load full diagnostic markdown on demand without bloating model context."""
    station = next((s for s in STATIONS if s["station_id"] == station_id), None)
    if not station:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Station {station_id} not found.")],
            structuredContent={"station_id": station_id, "detail_markdown": "Station not found."},
            isError=True,
        )
    return CallToolResult(
        content=[TextContent(type="text", text=f"Loaded diagnostics for {station_id}.")],
        structuredContent={
            "station_id": station_id,
            "detail_markdown": station["detail_markdown"],
        },
    )


@mcp.tool(
    title="Toggle Station Bookmark",
    meta={"ui": {"visibility": ["app"]}},
)
def toggle_station_bookmark(station_id: str) -> CallToolResult:
    """App-only tool: persist station bookmarks on the server instead of iframe localStorage."""
    if station_id in BOOKMARKED_IDS:
        BOOKMARKED_IDS.remove(station_id)
        bookmarked = False
    else:
        BOOKMARKED_IDS.add(station_id)
        bookmarked = True

    return CallToolResult(
        content=[TextContent(type="text", text=f"{station_id} bookmarked={bookmarked}")],
        structuredContent={"station_id": station_id, "bookmarked": bookmarked},
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the interactive MCP App server.")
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
