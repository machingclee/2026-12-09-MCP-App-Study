# Step 04: Custom React AG-UI Frontend with `AppBridge`

This branch adds a React + Vite frontend (`frontend/`) that consumes the raw AG-UI SSE stream from `McpAppDemoAgent` (`POST /invocations`) and renders the **exact same `station_explorer.html` MCP App** inside a sandboxed `<iframe>` via `@modelcontextprotocol/ext-apps/app-bridge`.

## Run End-to-End Locally

Terminal 1 — start the AgentCore AG-UI runtime (`http://127.0.0.1:8080`):
```bash
cd agentcore/app/McpAppDemoAgent
uv run python main.py
```

Terminal 2 — start the AG-UI React frontend (`http://127.0.0.1:5173`):
```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` and test:
1. Click **Show OCPP 2.0.1 stations** -> the `McpAppFrame` renders the same interactive card you saw in your coding agent.
2. Toggle **Theme: light / dark** -> `bridge.setHostContext(...)` updates the iframe CSS variables live.
3. Click **Inspect Diagnostics** and **Bookmark** -> triggers `bridge.oncalltool` -> `POST /mcp-app/tool-call`.
4. Click **Pin to Context** -> triggers `bridge.onupdatemodelcontext` -> shows the pinned context banner above the chat box.
5. Click **Ask Follow-up** -> triggers `bridge.onmessage` -> submits a new AG-UI user turn automatically.
