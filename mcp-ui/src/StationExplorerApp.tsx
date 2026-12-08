import { useMemo, useState } from 'react';
import {
  useApp,
  useHostFonts,
  useHostStyleVariables,
} from '@modelcontextprotocol/ext-apps/react';

interface StationSummary {
  station_id: string;
  name: string;
  district: string;
  protocol: string;
  power_kw: number;
  status: 'ONLINE' | 'CHARGING' | 'MAINTENANCE';
  tags: string[];
  doc_url: string;
  summary: string;
  bookmarked?: boolean;
}

interface SearchPayload {
  query: string;
  total_found: number;
  stations: StationSummary[];
}

export function StationExplorerApp() {
  const [pendingQuery, setPendingQuery] = useState<string>('');
  const [payload, setPayload] = useState<SearchPayload | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [tagFilter, setTagFilter] = useState<string>('ALL');
  const [detailsById, setDetailsById] = useState<Record<string, string>>({});
  const [loadingId, setLoadingId] = useState<string | null>(null);
  const [pinnedId, setPinnedId] = useState<string | null>(null);

  const { app, isConnected, error } = useApp({
    appInfo: { name: 'HkevStationExplorer', version: '0.2.0' },
    capabilities: {},
    onAppCreated: (createdApp) => {
      createdApp.ontoolinput = ({ arguments: args }) => {
        const q = typeof args?.query === 'string' ? args.query : '';
        if (q) setPendingQuery(q);
      };

      createdApp.ontoolresult = (result) => {
        const structured = result.structuredContent as SearchPayload | undefined;
        if (structured && Array.isArray(structured.stations)) {
          setPayload(structured);
        }
      };
    },
  });

  // Sync host theme (light/dark), CSS variables, and custom fonts live.
  useHostStyleVariables(app, app?.getHostContext());
  useHostFonts(app, app?.getHostContext());

  const hostCaps = app?.getHostCapabilities();
  const canCallTools = Boolean(hostCaps?.serverTools);
  const canSendMessage = Boolean(hostCaps?.message);
  const canOpenLinks = Boolean(hostCaps?.openLinks);
  const canUpdateContext = Boolean(hostCaps?.updateModelContext);

  const allTags = useMemo(() => {
    if (!payload) return [];
    const set = new Set<string>();
    payload.stations.forEach((s) => s.tags.forEach((t) => set.add(t)));
    return Array.from(set);
  }, [payload]);

  const filteredStations = useMemo(() => {
    if (!payload) return [];
    return payload.stations.filter((s) => {
      if (statusFilter !== 'ALL' && s.status !== statusFilter) return false;
      if (tagFilter !== 'ALL' && !s.tags.includes(tagFilter)) return false;
      return true;
    });
  }, [payload, statusFilter, tagFilter]);

  const handleInspectDetail = async (stationId: string) => {
    if (!app || !canCallTools) return;
    if (detailsById[stationId]) {
      setDetailsById((prev) => {
        const next = { ...prev };
        delete next[stationId];
        return next;
      });
      return;
    }

    setLoadingId(stationId);
    try {
      const result = await app.callServerTool({
        name: 'get_station_detail',
        arguments: { station_id: stationId },
      });
      const md = (result.structuredContent as { detail_markdown?: string } | undefined)
        ?.detail_markdown;
      if (md) {
        setDetailsById((prev) => ({ ...prev, [stationId]: md }));
      }
    } finally {
      setLoadingId(null);
    }
  };

  const handleToggleBookmark = async (stationId: string) => {
    if (!app || !canCallTools) return;
    const result = await app.callServerTool({
      name: 'toggle_station_bookmark',
      arguments: { station_id: stationId },
    });
    const nextState = (result.structuredContent as { bookmarked?: boolean } | undefined)
      ?.bookmarked;
    if (typeof nextState === 'boolean') {
      setPayload((prev) =>
        prev
          ? {
              ...prev,
              stations: prev.stations.map((s) =>
                s.station_id === stationId ? { ...s, bookmarked: nextState } : s,
              ),
            }
          : prev,
      );
    }
  };

  const handleOpenSpec = async (url: string) => {
    if (!app || !canOpenLinks) return;
    await app.openLink({ url });
  };

  const handleAskFollowUp = async (station: StationSummary) => {
    if (!app || !canSendMessage) return;
    await app.sendMessage({
      role: 'user',
      content: [
        {
          type: 'text',
          text: `Give me an operational summary and checklist for ${station.name} (${station.station_id}, ${station.protocol}).`,
        },
      ],
    });
  };

  const handlePinToContext = async (station: StationSummary) => {
    if (!app || !canUpdateContext) return;
    const nextPinned = pinnedId === station.station_id ? null : station.station_id;
    setPinnedId(nextPinned);
    await app.updateModelContext({
      content: nextPinned
        ? [
            {
              type: 'text',
              text: `Selected EV station: ${station.name} (${station.station_id}), ${station.power_kw} kW, ${station.protocol}, status=${station.status}.`,
            },
          ]
        : [],
    });
  };

  if (error) {
    return (
      <div style={{ color: 'var(--color-text-danger, #cf222e)' }}>
        MCP App bridge error: {error.message}
      </div>
    );
  }

  if (!isConnected || !payload) {
    return (
      <div style={{ color: 'var(--color-text-secondary, #57606a)' }}>
        {pendingQuery
          ? `Searching EV stations for "${pendingQuery}"...`
          : 'Waiting for tool result...'}
      </div>
    );
  }

  const chipStyle = (active: boolean) => ({
    padding: '2px 9px',
    borderRadius: 999,
    cursor: 'pointer',
    fontSize: 12,
    border: '1px solid var(--color-border-primary, #d0d7de)',
    background: active
      ? 'var(--color-background-inverse, #1f2328)'
      : 'var(--color-background-secondary, #f6f8fa)',
    color: active
      ? 'var(--color-text-inverse, #ffffff)'
      : 'var(--color-text-primary, #1f2328)',
  });

  const actionButtonStyle = {
    padding: '4px 9px',
    borderRadius: 6,
    cursor: 'pointer',
    fontSize: 12,
    border: '1px solid var(--color-border-primary, #d0d7de)',
    background: 'var(--color-background-primary, #ffffff)',
    color: 'var(--color-text-primary, #1f2328)',
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
        <strong>HKEV Station Explorer: {payload.query || 'All Stations'}</strong>
        <span style={{ color: 'var(--color-text-secondary, #57606a)', fontSize: 12 }}>
          {filteredStations.length} / {payload.total_found} shown
        </span>
      </div>

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {['ALL', 'ONLINE', 'CHARGING', 'MAINTENANCE'].map((status) => (
          <button
            key={status}
            type="button"
            onClick={() => setStatusFilter(status)}
            style={chipStyle(statusFilter === status)}
          >
            {status}
          </button>
        ))}
      </div>

      {allTags.length > 0 && (
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {['ALL', ...allTags].map((tag) => (
            <button
              key={tag}
              type="button"
              onClick={() => setTagFilter(tag)}
              style={chipStyle(tagFilter === tag)}
            >
              #{tag}
            </button>
          ))}
        </div>
      )}

      {filteredStations.map((station) => {
        const detail = detailsById[station.station_id];
        const isPinned = pinnedId === station.station_id;
        return (
          <div
            key={station.station_id}
            style={{
              padding: 10,
              borderRadius: 8,
              border: '1px solid var(--color-border-primary, #d0d7de)',
              background: 'var(--color-background-secondary, #f6f8fa)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <span style={{ fontWeight: 600 }}>
                {station.name} ({station.station_id})
              </span>
              <span style={{ fontSize: 11, fontWeight: 600 }}>
                {station.status} · {station.power_kw} kW
              </span>
            </div>

            <div style={{ fontSize: 12, color: 'var(--color-text-secondary, #57606a)', marginTop: 2 }}>
              {station.district} · {station.protocol}
            </div>

            <p style={{ margin: '6px 0 8px' }}>{station.summary}</p>

            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {canCallTools && (
                <button
                  type="button"
                  disabled={loadingId === station.station_id}
                  onClick={() => handleInspectDetail(station.station_id)}
                  style={actionButtonStyle}
                >
                  {loadingId === station.station_id
                    ? 'Loading...'
                    : detail
                      ? 'Hide Diagnostics'
                      : 'Inspect Diagnostics'}
                </button>
              )}

              {canCallTools && (
                <button
                  type="button"
                  onClick={() => handleToggleBookmark(station.station_id)}
                  style={actionButtonStyle}
                >
                  {station.bookmarked ? 'Bookmarked' : 'Bookmark'}
                </button>
              )}

              {canOpenLinks && station.doc_url && (
                <button
                  type="button"
                  onClick={() => handleOpenSpec(station.doc_url)}
                  style={actionButtonStyle}
                >
                  Open Spec
                </button>
              )}

              {canSendMessage && (
                <button
                  type="button"
                  onClick={() => handleAskFollowUp(station)}
                  style={actionButtonStyle}
                >
                  Ask Follow-up
                </button>
              )}

              {canUpdateContext && (
                <button
                  type="button"
                  onClick={() => handlePinToContext(station)}
                  style={actionButtonStyle}
                >
                  {isPinned ? 'Pinned to Next Turn' : 'Pin to Context'}
                </button>
              )}
            </div>

            {detail && (
              <pre
                style={{
                  marginTop: 8,
                  padding: 8,
                  maxHeight: 220,
                  overflow: 'auto',
                  whiteSpace: 'pre-wrap',
                  fontSize: 12,
                  borderRadius: 6,
                  border: '1px solid var(--color-border-secondary, #e5e7eb)',
                  background: 'var(--color-background-primary, #ffffff)',
                  color: 'var(--color-text-primary, #1f2328)',
                }}
              >
                {detail}
              </pre>
            )}
          </div>
        );
      })}
    </div>
  );
}
