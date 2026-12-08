# Step 05: Node.js BFF with `@ag-ui/mcp-apps-middleware`

This branch adds an optional Node.js Express Backend-for-Frontend (`bff/`) showing **Path B**: proxying AG-UI and MCP Apps through `@ag-ui/mcp-apps-middleware` (`0.1.3`) and `@ag-ui/client` (`1.0.5`).

Because `MCPAppsMiddleware` relies on Node's `crypto` module (`createHash`, `randomUUID`), it runs on Node.js rather than in the browser. It uses `forwardedProps.__proxiedMCPRequest` + `serverHash` to route iframe `resources/read` and app-only `tools/call` directly to `McpAppDemoMcp` (`http://127.0.0.1:8000/mcp`) without exposing MCP server URLs or auth tokens to the browser.

## Run All Three Tiers Locally

Terminal 1 — AgentCore MCP runtime (`http://127.0.0.1:8000/mcp`):
```bash
cd agentcore/app/McpAppDemoAgent
uv run python mcp_main.py
```

Terminal 2 — AgentCore AG-UI runtime (`http://127.0.0.1:8080`):
```bash
cd agentcore/app/McpAppDemoAgent
uv run python main.py
```

Terminal 3 — Node.js `MCPAppsMiddleware` BFF (`http://127.0.0.1:3001`):
```bash
cd bff
npm install
npm run dev
```

Terminal 4 — React AG-UI Frontend pointing at the BFF (`http://127.0.0.1:5173`):
```bash
cd frontend
VITE_AGUI_BASE_URL=http://127.0.0.1:3001 npm run dev
```
