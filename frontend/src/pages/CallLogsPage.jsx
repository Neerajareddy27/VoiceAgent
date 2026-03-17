import { useState, useEffect } from 'react';
import api from '../services/api';

export default function CallLogsPage({ company }) {
  const [logs, setLogs] = useState([]);
  const [agents, setAgents] = useState([]);
  const [filter, setFilter] = useState({ agent_id: '', intent: '' });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/api/v1/agents/', { params: { company_id: company.id } }).then(r => setAgents(r.data));
    loadLogs();
  }, []);

  const loadLogs = async (f = filter) => {
    setLoading(true);
    try {
      const params = { company_id: company.id, limit: 100 };
      if (f.agent_id) params.agent_id = f.agent_id;
      if (f.intent) params.intent = f.intent;
      const res = await api.get('/api/v1/calls/', { params });
      setLogs(res.data);
    } finally {
      setLoading(false);
    }
  };

  const handleFilter = (key, value) => {
    const newFilter = { ...filter, [key]: value };
    setFilter(newFilter);
    loadLogs(newFilter);
  };

  const INTENTS = ['booking', 'inquiry', 'order', 'cancellation', 'complaint', 'general'];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Call Logs</h1>
          <p className="page-subtitle">All conversations across your agents</p>
        </div>
        <button className="btn btn-secondary" onClick={() => loadLogs()}>↻ Refresh</button>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
        <select style={{ width: 'auto', minWidth: 160 }} value={filter.agent_id}
          onChange={e => handleFilter('agent_id', e.target.value)}>
          <option value="">All Agents</option>
          {agents.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
        </select>
        <select style={{ width: 'auto', minWidth: 140 }} value={filter.intent}
          onChange={e => handleFilter('intent', e.target.value)}>
          <option value="">All Intents</option>
          {INTENTS.map(i => <option key={i} value={i}>{i}</option>)}
        </select>
        <span style={{ color: 'var(--muted)', fontSize: 13, alignSelf: 'center' }}>
          {logs.length} results
        </span>
      </div>

      <div className="card">
        {loading ? (
          <div className="empty-state"><span className="icon">⏳</span><p>Loading...</p></div>
        ) : logs.length === 0 ? (
          <div className="empty-state">
            <span className="icon">📭</span>
            <p>No calls found. Test your agent on the Dashboard!</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Caller Said</th>
                  <th>Agent Reply</th>
                  <th>Intent</th>
                  <th>Sentiment</th>
                  <th>Duration</th>
                </tr>
              </thead>
              <tbody>
                {logs.map(log => (
                  <tr key={log.id}>
                    <td style={{ color: 'var(--muted)', whiteSpace: 'nowrap' }}>
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td style={{ maxWidth: 220 }}>
                      <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 220 }}
                        title={log.caller_transcript}>
                        {log.caller_transcript || '—'}
                      </div>
                    </td>
                    <td style={{ maxWidth: 260 }}>
                      <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 260 }}
                        title={log.agent_response}>
                        {log.agent_response || '—'}
                      </div>
                    </td>
                    <td><span className={`tag tag-${log.intent || 'general'}`}>{log.intent || 'general'}</span></td>
                    <td><span className={`tag tag-${log.sentiment || 'neutral'}`}>{log.sentiment || 'neutral'}</span></td>
                    <td style={{ color: 'var(--muted)' }}>{log.duration_seconds?.toFixed(1)}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}