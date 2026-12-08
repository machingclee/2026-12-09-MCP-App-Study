# Step 02: App-Only Tools, Host Theming, and Capability Gating

This branch upgrades the barebone MCP App with full SEP-1865 bidirectional capabilities:
- **App-only tools** (`meta={"ui": {"visibility": ["app"]}}`): `get_station_detail` loads large diagnostic markdown on demand; `toggle_station_bookmark` persists state on the server instead of relying on iframe `localStorage`.
- **Host theming**: `useHostStyleVariables` and `useHostFonts` from `@modelcontextprotocol/ext-apps/react` apply the host's `--color-*` and `--font-sans` CSS variables automatically across light and dark modes.
- **Capability-gated host actions**: `app.openLink()`, `app.sendMessage()`, and `app.updateModelContext()` only render when advertised by `app.getHostCapabilities()`.

## Rebuild & Smoke Test

```bash
cd mcp-ui && npm run build
cd ../mcp-server && uv run python test_mcp.py
```

Reload the MCP server in your coding agent and re-run `search_stations` to try:
1. Clicking **Inspect Diagnostics** (triggers `app.callServerTool("get_station_detail")`).
2. Clicking **Bookmark** (triggers `app.callServerTool("toggle_station_bookmark")`).
3. Toggling light/dark mode in your coding agent (the card updates live via `useHostStyleVariables`).
4. Clicking **Ask Follow-up** or **Pin to Context**.
