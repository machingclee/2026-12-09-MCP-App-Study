# Step 01: Barebone Local MCP App

This branch builds the smallest working MCP App:
1. `mcp-ui/` compiles a React component (`@modelcontextprotocol/ext-apps/react`) into a single self-contained HTML file (`mcp-server/ui_dist/station_explorer.html`) using `vite-plugin-singlefile`.
2. `mcp-server/server.py` exposes that HTML at `ui://hkev-demo/station-explorer.html` (`text/html;profile=mcp-app`) and links it to the `search_stations` tool via `_meta.ui.resourceUri`.

## 1. Build the Single-File UI

```bash
cd mcp-ui
npm install
npm run build
```

## 2. Install Python Dependencies & Run Smoke Test

```bash
cd ../mcp-server
uv sync
uv run python test_mcp.py
```

## 3. Test in Your Coding Agent (Local Stdio MCP Server)

Add this server entry to your coding agent's MCP configuration (e.g., Antigravity plugin `mcp_config.json`, Claude Desktop `claude_desktop_config.json`, or Cursor `.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "hkev-station-demo": {
      "command": "uv",
      "args": [
        "--directory",
        "/Users/chingcheonglee/Repos/mcp/2026-12-09-MCP-App-Study/mcp-server",
        "run",
        "server.py"
      ]
    }
  }
}
```

Then ask your coding agent:
> "Search HKEV EV charging stations using `search_stations` for OCPP."

Your coding agent will call `search_stations`, fetch `ui://hkev-demo/station-explorer.html`, and render the interactive station filter card inline.
