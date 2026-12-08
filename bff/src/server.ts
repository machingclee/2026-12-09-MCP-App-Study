import cors from 'cors';
import express from 'express';
import { HttpAgent, type BaseEvent, type RunAgentInput } from '@ag-ui/client';
import {
  MCPAppsMiddleware,
  getServerHash,
  type MCPClientConfigHTTP,
} from '@ag-ui/mcp-apps-middleware';
import { lastValueFrom, toArray } from 'rxjs';

const PORT = Number(process.env.PORT || 3001);
const AGUI_UPSTREAM_URL = process.env.AGUI_UPSTREAM_URL || 'http://127.0.0.1:8080/invocations';
const MCP_SERVER_URL = process.env.MCP_SERVER_URL || 'http://127.0.0.1:8000/mcp';

const mcpServerConfig: MCPClientConfigHTTP = {
  type: 'http',
  serverId: 'hkev-demo-mcp',
  url: MCP_SERVER_URL,
  ...(process.env.MCP_BEARER_TOKEN
    ? { headers: { Authorization: `Bearer ${process.env.MCP_BEARER_TOKEN}` } }
    : {}),
};

const serverHash = getServerHash(mcpServerConfig);

const mcpMiddleware = new MCPAppsMiddleware({
  mcpServers: [mcpServerConfig],
  discoveryFailureMode: 'continue',
});

function createUpstreamAgent(): HttpAgent {
  return new HttpAgent({
    url: AGUI_UPSTREAM_URL,
    ...(process.env.AGUI_BEARER_TOKEN
      ? { headers: { Authorization: `Bearer ${process.env.AGUI_BEARER_TOKEN}` } }
      : {}),
  });
}

async function runProxiedMcpRequest(method: 'resources/read' | 'tools/call', params: Record<string, unknown>) {
  const upstream = createUpstreamAgent();
  const input: RunAgentInput = {
    threadId: `proxy-${Date.now()}`,
    runId: `run-${Date.now()}`,
    messages: [],
    state: {},
    tools: [],
    context: [],
    forwardedProps: {
      __proxiedMCPRequest: {
        serverId: mcpServerConfig.serverId,
        serverHash,
        method,
        params,
      },
    },
  };

  // Invoke mcpMiddleware.run(input, upstream) directly so __proxiedMCPRequest is intercepted
  // before hitting the upstream AG-UI agent (HttpAgent.run() alone skips registered middlewares).
  const events = await lastValueFrom(mcpMiddleware.run(input, upstream).pipe(toArray()));
  const finished = events.find((e): e is BaseEvent & { result?: unknown } => e.type === 'RUN_FINISHED');
  return finished?.result;
}

const app = express();
app.use(cors({ origin: ['http://localhost:5173', 'http://127.0.0.1:5173'] }));
app.use(express.json({ limit: '4mb' }));

app.get('/ping', (_req, res) => {
  res.json({
    status: 'ok',
    aguiUpstream: AGUI_UPSTREAM_URL,
    mcpServer: MCP_SERVER_URL,
    serverHash,
  });
});

/**
 * Forward AG-UI turns through HttpAgent + MCPAppsMiddleware and stream SSE back to the browser.
 */
app.post('/invocations', (req, res) => {
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  res.flushHeaders();

  const upstream = createUpstreamAgent();
  const subscription = mcpMiddleware.run(req.body as RunAgentInput, upstream).subscribe({
    next: (event: BaseEvent) => {
      res.write(`data: ${JSON.stringify(event)}\n\n`);
    },
    error: (err: unknown) => {
      const message = err instanceof Error ? err.message : String(err);
      res.write(`data: ${JSON.stringify({ type: 'RUN_ERROR', message })}\n\n`);
      res.end();
    },
    complete: () => {
      res.end();
    },
  });

  res.on('close', () => {
    if (!res.writableEnded) {
      subscription.unsubscribe();
    }
  });
});

/**
 * Proxy `resources/read` to McpAppDemoMcp via MCPAppsMiddleware's __proxiedMCPRequest channel.
 */
app.get('/mcp-app/resource', async (req, res) => {
  const uri = String(req.query.uri || '');
  if (!uri.startsWith('ui://')) {
    res.status(400).json({ error: 'uri must start with ui://' });
    return;
  }

  try {
    const result = (await runProxiedMcpRequest('resources/read', { uri })) as
      | { contents?: Array<{ text?: string; mimeType?: string }>; error?: string }
      | undefined;

    if (result?.error) {
      res.status(502).json({ error: result.error });
      return;
    }

    const first = result?.contents?.[0];
    if (!first?.text) {
      res.status(404).json({ error: `Resource not found: ${uri}` });
      return;
    }

    res.setHeader('Content-Type', first.mimeType || 'text/html;profile=mcp-app');
    res.send(first.text);
  } catch (err) {
    res.status(502).json({ error: err instanceof Error ? err.message : String(err) });
  }
});

/**
 * Proxy app-only `tools/call` requests from the iframe to McpAppDemoMcp via MCPAppsMiddleware.
 */
app.post('/mcp-app/tool-call', async (req, res) => {
  const { name, arguments: args } = req.body as {
    name?: string;
    arguments?: Record<string, unknown>;
  };

  if (!name) {
    res.status(400).json({ error: 'Tool name is required' });
    return;
  }

  try {
    const result = await runProxiedMcpRequest('tools/call', {
      name,
      arguments: args ?? {},
    });
    res.json(result);
  } catch (err) {
    res.status(502).json({ error: err instanceof Error ? err.message : String(err) });
  }
});

app.listen(PORT, '127.0.0.1', () => {
  console.log(`AG-UI MCPAppsMiddleware BFF listening on http://127.0.0.1:${PORT}`);
  console.log(`  AG-UI upstream: ${AGUI_UPSTREAM_URL}`);
  console.log(`  MCP upstream:   ${MCP_SERVER_URL} (serverHash=${serverHash})`);
});
