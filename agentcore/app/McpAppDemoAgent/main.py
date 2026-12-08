"""AgentCore AG-UI runtime (port 8080): Strands Agent emitting MCP App ACTIVITY_SNAPSHOT events."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any, AsyncIterator

import uvicorn
from ag_ui.core import ActivitySnapshotEvent
from ag_ui_strands import StrandsAgent, StrandsAgentConfig, ToolBehavior, create_strands_app
from dotenv import load_dotenv
from fastapi import HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from strands import Agent

from model.load import load_model
from tools import tools
from tools.station_data import (
    APP_MIME_TYPE,
    APP_URI,
    get_station_detail_data,
    toggle_station_bookmark_data,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_PROJECT_ROOT / "agentcore" / ".env.local", override=True)

APP_HTML_PATH = Path(__file__).resolve().parent / "ui_dist" / "station_explorer.html"

SYSTEM_PROMPT = (
    "You are an HKEV EV charging operations assistant. "
    "Whenever the user asks about charging stations, OCPP, OCPI, or charger status, "
    "call `search_stations` first and then summarize the returned stations concisely."
)


def _normalize_result_dict(raw: Any) -> dict[str, Any]:
    """Normalize Strands tool result payload (dict or JSON string) into a dict."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return {"query": "", "total_found": 0, "stations": []}


async def emit_station_mcp_app(result_ctx) -> AsyncIterator[Any]:
    """Emit a standard AG-UI mcp-apps ACTIVITY_SNAPSHOT right after search_stations completes."""
    structured = _normalize_result_dict(result_ctx.result_data)
    stations = structured.get("stations", [])
    summary_text = f"Rendered {len(stations)} EV charging stations."

    yield ActivitySnapshotEvent(
        message_id=f"mcp-app-{uuid.uuid4().hex[:12]}",
        activity_type="mcp-apps",
        content={
            "toolCallId": result_ctx.tool_use_id,
            "resourceUri": APP_URI,
            "serverId": "hkev-demo",
            "toolInput": result_ctx.tool_input if isinstance(result_ctx.tool_input, dict) else {},
            "result": {
                "content": [{"type": "text", "text": summary_text}],
                "structuredContent": structured,
                "isError": False,
            },
        },
        replace=True,
    )


agent = Agent(
    model=load_model(),
    system_prompt=SYSTEM_PROMPT,
    tools=tools,
)

config = StrandsAgentConfig(
    tool_behaviors={
        "search_stations": ToolBehavior(
            custom_result_handler=emit_station_mcp_app,
        ),
    },
)

agui_agent = StrandsAgent(
    agent=agent,
    name="McpAppDemoAgent",
    description="Strands Agent streaming AG-UI events plus MCP App ACTIVITY_SNAPSHOT cards",
    config=config,
)

app = create_strands_app(
    agui_agent,
    path="/invocations",
    ping_path="/ping",
    origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3001"],
)


@app.get("/mcp-app/resource")
async def get_mcp_app_resource(uri: str = Query(...)):
    """Serve the allowlisted ui:// single-file HTML bundle to AG-UI frontends."""
    if uri != APP_URI:
        raise HTTPException(status_code=404, detail="Unknown MCP App resource URI")
    return PlainTextResponse(
        content=APP_HTML_PATH.read_text(encoding="utf-8"),
        media_type=APP_MIME_TYPE,
    )


class AppToolCallRequest(BaseModel):
    name: str
    arguments: dict[str, Any] = {}


@app.post("/mcp-app/tool-call")
async def invoke_mcp_app_tool(req: AppToolCallRequest):
    """Execute allowlisted app-only tools requested by the iframe via AppBridge."""
    if req.name == "get_station_detail":
        station_id = str(req.arguments.get("station_id", ""))
        payload, is_error = get_station_detail_data(station_id)
        return {
            "content": [{"type": "text", "text": f"Diagnostics for {station_id}"}],
            "structuredContent": payload,
            "isError": is_error,
        }

    if req.name == "toggle_station_bookmark":
        station_id = str(req.arguments.get("station_id", ""))
        payload = toggle_station_bookmark_data(station_id)
        return {
            "content": [{"type": "text", "text": f"{station_id} bookmarked={payload['bookmarked']}"}],
            "structuredContent": payload,
            "isError": False,
        }

    raise HTTPException(status_code=403, detail=f"Tool '{req.name}' is not exposed to MCP Apps")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
