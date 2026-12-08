import { useMemo, useState } from 'react';
import { useApp } from '@modelcontextprotocol/ext-apps/react';

interface StationSummary {
  station_id: string;
  name: string;
  district: string;
  protocol: string;
  power_kw: number;
  status: 'ONLINE' | 'CHARGING' | 'MAINTENANCE';
  tags: string[];
  summary: string;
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

  const { isConnected, error } = useApp({
    appInfo: { name: 'HkevStationExplorer', version: '0.1.0' },
    capabilities: {},
    onAppCreated: (createdApp) => {
      // Register listeners before connect() finishes so initial events are never missed.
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

  const filteredStations = useMemo(() => {
    if (!payload) return [];
    if (statusFilter === 'ALL') return payload.stations;
    return payload.stations.filter((s) => s.status === statusFilter);
  }, [payload, statusFilter]);

  if (error) {
    return <div style={{ color: '#cf222e' }}>MCP App bridge error: {error.message}</div>;
  }

  if (!isConnected || !payload) {
    return (
      <div style={{ color: '#57606a' }}>
        {pendingQuery ? `Searching EV stations for "${pendingQuery}"...` : 'Waiting for tool result...'}
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <strong>HKEV Station Explorer: {payload.query || 'All Stations'}</strong>
        <span style={{ color: '#57606a' }}>{filteredStations.length} / {payload.total_found} shown</span>
      </div>

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {['ALL', 'ONLINE', 'CHARGING', 'MAINTENANCE'].map((status) => (
          <button
            key={status}
            type="button"
            onClick={() => setStatusFilter(status)}
            style={{
              padding: '3px 10px',
              borderRadius: 999,
              cursor: 'pointer',
              border: '1px solid #d0d7de',
              background: statusFilter === status ? '#1f2328' : '#f6f8fa',
              color: statusFilter === status ? '#ffffff' : '#1f2328',
              fontSize: 12,
            }}
          >
            {status}
          </button>
        ))}
      </div>

      {filteredStations.map((station) => (
        <div
          key={station.station_id}
          style={{
            padding: 10,
            borderRadius: 8,
            border: '1px solid #d0d7de',
            background: '#f6f8fa',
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
          <div style={{ fontSize: 12, color: '#57606a', marginTop: 2 }}>
            {station.district} · {station.protocol} · {station.tags.join(', ')}
          </div>
          <p style={{ margin: '6px 0 0' }}>{station.summary}</p>
        </div>
      ))}
    </div>
  );
}
