"""End-to-end verification of BOTH AgentCore runtimes (AG-UI main.py + MCP mcp_main.py)."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

os.environ["DEMO_MOCK_MODEL"] = "1"

from fastapi.testclient import TestClient
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from main import app as agui_app
from tools.station_data import APP_MIME_TYPE, APP_URI


def test_agui_runtime() -> None:
    client = TestClient(agui_app)

    ping = client.get("/ping")
    assert ping.status_code == 200
    print("[OK] AG-UI GET /ping -> 200")

    payload = {
        "threadId": "thread-demo-1",
        "runId": "run-demo-1",
        "messages": [{"id": "m1", "role": "user", "content": "Show OCPP charging stations"}],
        "state": {},
        "tools": [],
        "context": [],
        "forwardedProps": {},
    }
    events: list[dict] = []
    with client.stream("POST", "/invocations", json=payload) as resp:
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code}"
        for line in resp.iter_lines():
            if line.startswith("data: "):
                data_str = line[6:].strip()
                if data_str and data_str != "[DONE]":
                    events.append(json.loads(data_str))

    event_types = [e.get("type") for e in events]
    mcp_apps = [e for e in events if e.get("type") == "ACTIVITY_SNAPSHOT" and e.get("activityType") == "mcp-apps"]
    assert len(mcp_apps) == 1, f"Expected 1 mcp-apps ACTIVITY_SNAPSHOT, got {event_types}"
    snap = mcp_apps[0]["content"]
    assert snap["resourceUri"] == APP_URI
    assert len(snap["result"]["structuredContent"]["stations"]) >= 2
    print(f"[OK] AG-UI POST /invocations -> emitted ACTIVITY_SNAPSHOT ({snap['resourceUri']})")

    res = client.get("/mcp-app/resource", params={"uri": APP_URI})
    assert res.status_code == 200
    assert APP_MIME_TYPE in res.headers["content-type"]
    assert "<div id=\"root\">" in res.text
    print(f"[OK] AG-UI GET /mcp-app/resource -> {len(res.text):,} bytes HTML")

    detail = client.post(
        "/mcp-app/tool-call",
        json={"name": "get_station_detail", "arguments": {"station_id": "HKEV-KLN-001"}},
    )
    assert detail.status_code == 200
    assert "Diagnostic Notes" in detail.json()["structuredContent"]["detail_markdown"]
    print("[OK] AG-UI POST /mcp-app/tool-call (get_station_detail) -> 200")

    bm = client.post(
        "/mcp-app/tool-call",
        json={"name": "toggle_station_bookmark", "arguments": {"station_id": "HKEV-KLN-001"}},
    )
    assert bm.status_code == 200 and bm.json()["structuredContent"]["bookmarked"] is True
    print("[OK] AG-UI POST /mcp-app/tool-call (toggle_station_bookmark) -> bookmarked=True")


async def test_mcp_runtime() -> None:
    mcp_script = Path(__file__).resolve().parent / "mcp_main.py"
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(mcp_script), "--transport", "stdio"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool("search_stations", {"query": "OCPI"})
            assert len(res.structuredContent["stations"]) >= 1
            html_res = await session.read_resource(APP_URI)
            assert html_res.contents[0].mimeType == APP_MIME_TYPE
            print(f"[OK] MCP mcp_main.py -> search_stations + resources/read ({len(html_res.contents[0].text):,} bytes)")


if __name__ == "__main__":
    test_agui_runtime()
    asyncio.run(test_mcp_runtime())
