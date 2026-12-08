# Step 03: AgentCore Dual-Runtime Project (`AGUI` + `MCP`)

This branch moves the MCP App into a dual-runtime Amazon Bedrock AgentCore layout (`agentcore/agentcore/agentcore.json`):
- **`McpAppDemoMcp` (`mcp_main.py`, port `8000`, `protocol: "MCP"`)**: Stateless Streamable HTTP `FastMCP` server exposing `search_stations`, app-only tools (`get_station_detail`, `toggle_station_bookmark`), and `ui://hkev-demo/station-explorer.html`.
- **`McpAppDemoAgent` (`main.py`, port `8080`, `protocol: "AGUI"`)**: Strands `Agent` wrapped with `ag_ui_strands.StrandsAgent` using `ToolBehavior(custom_result_handler=emit_station_mcp_app)` to emit standard `ACTIVITY_SNAPSHOT` (`activityType: "mcp-apps"`) events over SSE, plus `GET /mcp-app/resource` and `POST /mcp-app/tool-call`.
- Both runtimes share `codeLocation: "app/McpAppDemoAgent/"`, the exact same Python domain tools (`tools/station_data.py`), and the exact same single-file HTML bundle (`ui_dist/station_explorer.html`).

## 1. Build the Single-File UI into AgentCore

```bash
cd mcp-ui && npm run build
```

## 2. Install AgentCore Python Dependencies & Run Dual-Runtime Tests

```bash
cd ../agentcore/app/McpAppDemoAgent
uv sync --python 3.12
uv run python test_agentcore.py
```

## 3. Run Both Runtimes Locally

Terminal 1 (AG-UI runtime on `http://127.0.0.1:8080`):
```bash
cd agentcore/app/McpAppDemoAgent
uv run python main.py
```

Terminal 2 (MCP Streamable HTTP runtime on `http://127.0.0.1:8000/mcp`):
```bash
cd agentcore/app/McpAppDemoAgent
uv run python mcp_main.py
```

> By default, `model/load.py` uses `LocalDemoModel` (a deterministic Strands `Model` subclass) so you can test the full Strands -> AG-UI `ACTIVITY_SNAPSHOT` pipeline with zero API keys. Set `OPENAI_API_KEY` or `DEEPSEEK_API_KEY` in `agentcore/agentcore/.env.local` to use a live LLM.
