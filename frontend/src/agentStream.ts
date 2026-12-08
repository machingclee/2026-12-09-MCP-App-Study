/**
 * Minimal AG-UI SSE stream consumer modeled after doc-project/frontend/src/components/FloatingChatBot/agentStream.ts.
 * Handles text deltas, tool lifecycle events, and standard `ACTIVITY_SNAPSHOT` (`activityType: "mcp-apps"`) events.
 */

export interface McpAppActivityPayload {
  messageId: string;
  toolCallId: string;
  resourceUri: string;
  serverId?: string;
  toolInput: Record<string, unknown>;
  result: {
    content?: Array<{ type: string; text?: string }>;
    structuredContent?: Record<string, unknown>;
    isError?: boolean;
  };
}

export type AgentStreamEvent =
  | { kind: 'text'; content: string }
  | { kind: 'tool_start'; toolName: string }
  | { kind: 'tool_result'; toolName: string }
  | { kind: 'mcp_app'; activity: McpAppActivityPayload };

export async function runAgentTurn(params: {
  agentBaseUrl: string;
  threadId: string;
  runId: string;
  messageId: string;
  content: string;
  context?: Array<{ description: string; value: string }>;
  emit: (event: AgentStreamEvent) => void;
}): Promise<string> {
  const response = await fetch(`${params.agentBaseUrl}/invocations`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({
      threadId: params.threadId,
      runId: params.runId,
      messages: [{ id: params.messageId, role: 'user', content: params.content }],
      state: {},
      tools: [],
      context: params.context ?? [],
      forwardedProps: {},
    }),
  });

  if (!response.ok || !response.body) {
    const errText = await response.text().catch(() => 'Unknown error');
    throw new Error(`AG-UI error (${response.status}): ${errText}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let accumulatedText = '';
  const toolNamesById = new Map<string, string>();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? '';

    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      const dataStr = line.slice(6).trim();
      if (!dataStr || dataStr === '[DONE]') continue;

      let event: Record<string, unknown>;
      try {
        event = JSON.parse(dataStr);
      } catch {
        continue;
      }

      const type = String(event.type ?? '');

      if (type === 'TOOL_CALL_START') {
        const toolName = String(event.toolCallName ?? event.tool_call_name ?? 'tool');
        const toolCallId = String(event.toolCallId ?? event.tool_call_id ?? '');
        if (toolCallId) toolNamesById.set(toolCallId, toolName);
        params.emit({ kind: 'tool_start', toolName });
        continue;
      }

      if (type === 'TOOL_CALL_RESULT') {
        const toolCallId = String(event.toolCallId ?? event.tool_call_id ?? '');
        const toolName = toolNamesById.get(toolCallId) ?? 'tool';
        params.emit({ kind: 'tool_result', toolName });
        continue;
      }

      if (type === 'ACTIVITY_SNAPSHOT' && event.activityType === 'mcp-apps' && event.content) {
        const c = event.content as Record<string, unknown>;
        params.emit({
          kind: 'mcp_app',
          activity: {
            messageId: String(event.messageId ?? event.message_id ?? crypto.randomUUID()),
            toolCallId: String(c.toolCallId ?? ''),
            resourceUri: String(c.resourceUri ?? ''),
            serverId: typeof c.serverId === 'string' ? c.serverId : undefined,
            toolInput: (c.toolInput as Record<string, unknown>) ?? {},
            result: (c.result as McpAppActivityPayload['result']) ?? {},
          },
        });
        continue;
      }

      if (type === 'TEXT_MESSAGE_CONTENT' || type === 'text') {
        const chunk = String(event.delta ?? event.content ?? '');
        if (chunk) {
          accumulatedText += chunk;
          params.emit({ kind: 'text', content: accumulatedText });
        }
      }
    }
  }

  return accumulatedText;
}
