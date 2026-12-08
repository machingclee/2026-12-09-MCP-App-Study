# MCP Apps Study: From Barebone Local MCP App to AgentCore Dual-Runtime & AG-UI

A progressive, branch-by-branch hands-on study project showing how to build one single-file MCP App (`ui://` resource + `text/html;profile=mcp-app`) and deliver the exact same interactive UI to both:

1. **Coding Agents** consuming an MCP server (Antigravity, Claude Desktop, Cursor, VS Code Copilot).
2. **A Custom AG-UI React Frontend** consuming a Strands Agent running on Amazon Bedrock AgentCore.

## Branch Progression

Each step lives on its own branch building directly on the previous branch:

| Branch | What You Build & Learn |
| --- | --- |
| `main` | Project overview and `.gitignore` |
| `step-01-barebone-mcp-app` | Minimal React MCP App (`@modelcontextprotocol/ext-apps/react` + `vite-plugin-singlefile`) served by a local Python `FastMCP` server (`stdio` + `streamable-http`) ready to plug into a coding agent |
| `step-02-app-only-tools-and-theming` | Bidirectional MCP App capabilities: app-only tools (`visibility: ["app"]`), `app.callServerTool()`, host theming (`useHostStyles`), `app.openLink()`, `app.sendMessage()`, and `app.updateModelContext()` |
| `step-03-agentcore-dual-runtime` | AgentCore project (`agentcore/agentcore.json`) with two Python runtimes sharing one codebase and one `ui_dist/` HTML bundle: `McpAppDemoMcp` (`MCP`) and `McpAppDemoAgent` (`AGUI` via Strands + `ag_ui_strands` `ToolBehavior.custom_result_handler` emitting `ACTIVITY_SNAPSHOT`) |
| `step-04-agui-react-frontend-app-bridge` | Custom React AG-UI frontend (`frontend/`) parsing `ACTIVITY_SNAPSHOT` (`activityType: "mcp-apps"`) over SSE and rendering the exact same sandboxed iframe via `@modelcontextprotocol/ext-apps/app-bridge` (`AppBridge` + `PostMessageTransport`) with live light/dark theme sync |
| `step-05-agui-mcp-apps-middleware-bff` | Alternative Node.js Express BFF (`bff/`) using `@ag-ui/mcp-apps-middleware` + `@ag-ui/client` (`HttpAgent`) for turnkey multi-server MCP Apps proxying |

## Inspecting Changes Between Steps

```bash
git checkout step-01-barebone-mcp-app
git diff step-01-barebone-mcp-app..step-02-app-only-tools-and-theming --stat
```
