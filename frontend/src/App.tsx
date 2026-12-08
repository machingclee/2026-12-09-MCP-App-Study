import { useState } from 'react';
import { runAgentTurn, type McpAppActivityPayload } from './agentStream';
import { McpAppFrame } from './McpAppFrame';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  mcpApps: McpAppActivityPayload[];
}

const AGENT_BASE_URL =
  import.meta.env.VITE_AGUI_BASE_URL?.replace(/\/$/, '') || 'http://127.0.0.1:8080';

export function App() {
  const [theme, setTheme] = useState<'light' | 'dark'>('light');
  const [threadId] = useState(() => `thread-${crypto.randomUUID().slice(0, 8)}`);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [statusLine, setStatusLine] = useState<string | null>(null);
  const [pinnedContext, setPinnedContext] = useState<string | null>(null);

  const isDark = theme === 'dark';

  const sendMessage = async (rawText: string) => {
    const trimmed = rawText.trim();
    if (!trimmed || busy) return;

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: trimmed,
      mcpApps: [],
    };
    const assistantId = crypto.randomUUID();
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: 'assistant',
      content: '',
      mcpApps: [],
    };

    const attachedContext = pinnedContext
      ? [{ description: 'Pinned MCP App Context', value: pinnedContext }]
      : [];

    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setInput('');
    setPinnedContext(null);
    setBusy(true);
    setStatusLine('Connecting to AG-UI runtime...');

    try {
      await runAgentTurn({
        agentBaseUrl: AGENT_BASE_URL,
        threadId,
        runId: crypto.randomUUID(),
        messageId: userMsg.id,
        content: trimmed,
        context: attachedContext,
        emit: (event) => {
          if (event.kind === 'tool_start') {
            setStatusLine(`Running tool: ${event.toolName}...`);
          } else if (event.kind === 'tool_result') {
            setStatusLine(`Tool finished: ${event.toolName}`);
          } else if (event.kind === 'mcp_app') {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId
                  ? { ...m, mcpApps: [...m.mcpApps, event.activity] }
                  : m,
              ),
            );
          } else if (event.kind === 'text') {
            setMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, content: event.content } : m)),
            );
          }
        },
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setMessages((prev) =>
        prev.map((m) => (m.id === assistantId ? { ...m, content: `Error: ${msg}` } : m)),
      );
    } finally {
      setBusy(false);
      setStatusLine(null);
    }
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        background: isDark ? '#0d1117' : '#f6f8fa',
        color: isDark ? '#e6edf3' : '#1f2328',
        fontFamily: 'system-ui, -apple-system, sans-serif',
        padding: 20,
      }}
    >
      <div style={{ maxWidth: 780, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 14 }}>
        <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h2 style={{ margin: 0, fontSize: 18 }}>AG-UI Frontend + Shared MCP App Demo</h2>
            <div style={{ fontSize: 12, opacity: 0.75 }}>
              Endpoint: <code>{AGENT_BASE_URL}/invocations</code>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setTheme((t) => (t === 'light' ? 'dark' : 'light'))}
            style={{
              padding: '6px 12px',
              borderRadius: 8,
              cursor: 'pointer',
              border: `1px solid ${isDark ? '#30363d' : '#d0d7de'}`,
              background: isDark ? '#161b22' : '#ffffff',
              color: isDark ? '#e6edf3' : '#1f2328',
            }}
          >
            Theme: {theme}
          </button>
        </header>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {[
            'Show all HKEV charging stations',
            'Show OCPP 2.0.1 stations',
            'Which stations are in maintenance?',
          ].map((prompt) => (
            <button
              key={prompt}
              type="button"
              disabled={busy}
              onClick={() => sendMessage(prompt)}
              style={{
                padding: '5px 10px',
                borderRadius: 999,
                cursor: 'pointer',
                fontSize: 12,
                border: `1px solid ${isDark ? '#30363d' : '#d0d7de'}`,
                background: isDark ? '#161b22' : '#ffffff',
                color: isDark ? '#e6edf3' : '#1f2328',
              }}
            >
              {prompt}
            </button>
          ))}
        </div>

        <main style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {messages.map((m) => (
            <div
              key={m.id}
              style={{
                padding: 14,
                borderRadius: 10,
                background: isDark ? '#161b22' : '#ffffff',
                border: `1px solid ${isDark ? '#30363d' : '#d0d7de'}`,
                display: 'flex',
                flexDirection: 'column',
                gap: 10,
              }}
            >
              <div style={{ fontSize: 11, fontWeight: 700, opacity: 0.65 }}>
                {m.role === 'user' ? 'USER' : 'AGENT'}
              </div>

              {m.mcpApps.map((activity) => (
                <McpAppFrame
                  key={activity.messageId}
                  activity={activity}
                  agentBaseUrl={AGENT_BASE_URL}
                  theme={theme}
                  onSendMessage={(text) => sendMessage(text)}
                  onUpdateModelContext={(text) => setPinnedContext(text)}
                />
              ))}

              {m.content && (
                <div style={{ whiteSpace: 'pre-wrap', fontSize: 14, lineHeight: 1.55 }}>
                  {m.content}
                </div>
              )}
            </div>
          ))}
        </main>

        {statusLine && <div style={{ fontSize: 12, opacity: 0.7 }}>{statusLine}</div>}

        {pinnedContext && (
          <div
            style={{
              padding: '8px 10px',
              borderRadius: 8,
              fontSize: 12,
              background: isDark ? '#1c2d42' : '#ddf4ff',
              border: `1px solid ${isDark ? '#388bfd' : '#54aeff'}`,
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              gap: 8,
            }}
          >
            <span>Pinned context for next turn: {pinnedContext}</span>
            <button type="button" onClick={() => setPinnedContext(null)}>
              Clear
            </button>
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          style={{ display: 'flex', gap: 8 }}
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about HKEV charging stations..."
            style={{
              flex: 1,
              padding: '10px 12px',
              borderRadius: 8,
              border: `1px solid ${isDark ? '#30363d' : '#d0d7de'}`,
              background: isDark ? '#161b22' : '#ffffff',
              color: isDark ? '#e6edf3' : '#1f2328',
            }}
          />
          <button
            type="submit"
            disabled={busy}
            style={{
              padding: '10px 16px',
              borderRadius: 8,
              cursor: 'pointer',
              fontWeight: 600,
              border: 'none',
              background: '#0969da',
              color: '#ffffff',
            }}
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
