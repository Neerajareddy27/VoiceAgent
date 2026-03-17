import { useState, useEffect } from 'react';
import VoiceRecorder from '../components/VoiceRecorder';
import api from '../services/api';

export default function Dashboard({ company }) {
  const [agents, setAgents] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [conversation, setConversation] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [sessionId] = useState(() => crypto.randomUUID());

  useEffect(() => {
    loadAgents();
    loadAnalytics();
  }, [company.id]);

  const loadAgents = async () => {
    try {
      const res = await api.get('/api/v1/agents/', { params: { company_id: company.id } });
      setAgents(res.data);
      if (res.data.length > 0) setSelectedAgent(res.data[0]);
    } catch (err) {
      console.error('Failed to load agents', err);
    }
  };

  const loadAnalytics = async () => {
    try {
      const res = await api.get('/api/v1/calls/analytics', { params: { company_id: company.id, days: 7 } });
      setAnalytics(res.data);
    } catch (err) {
      console.error('Failed to load analytics', err);
    }
  };

  const handleVoiceResult = (result) => {
    if (result.error) {
      setConversation(prev => [...prev, { role: 'error', content: result.error }]);
      return;
    }
    setConversation(prev => [
      ...prev,
      { role: 'user', content: result.transcript },
      { role: 'assistant', content: result.text_response, meta: `${result.intent} · ${result.duration_seconds}s` },
    ]);
    if (result.audio_url) {
      const audio = new Audio(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}${result.audio_url}`);
      audio.play().catch(() => {});
    }
    loadAnalytics();
  };

  const INTENT_COLORS = { booking: '#6c63ff', inquiry: '#22c55e', order: '#f59e0b', complaint: '#ef4444', general: '#64748b' };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">{company.name} · {company.business_type}</p>
        </div>
        <span style={{ background: 'var(--bg3)', borderRadius: 8, padding: '6px 12px', fontSize: 12, color: 'var(--green)' }}>
          ● Live
        </span>
      </div>

      {/* Stats */}
      <div className="stats-row">
        {[
          { label: 'Total Calls (7d)', value: analytics?.total_calls ?? '—', icon: '📞' },
          { label: 'Avg Duration', value: analytics ? `${analytics.avg_duration_seconds}s` : '—', icon: '⏱' },
          { label: 'Top Intent', value: analytics ? Object.keys(analytics.by_intent || {})[0] || '—' : '—', icon: '🎯' },
          { label: 'Active Agents', value: agents.filter(a => a.is_active).length, icon: '🤖' },
        ].map((s, i) => (
          <div className="stat-card" key={i}>
            <div style={{ fontSize: 22, marginBottom: 8 }}>{s.icon}</div>
            <div className="stat-value">{s.value}</div>
            <div className="stat-label">{s.label}</div>
          </div>
        ))}
      </div>

      <div className="grid-2">
        {/* Voice Tester */}
        <div className="card">
          <div className="card-title">🎙️ Live Voice Test</div>

          {/* Agent selector */}
          {agents.length > 1 && (
            <div className="form-group" style={{ marginBottom: 16 }}>
              <label>Select Agent</label>
              <select value={selectedAgent?.id || ''} onChange={e => setSelectedAgent(agents.find(a => a.id === e.target.value))}>
                {agents.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
              </select>
            </div>
          )}

          {selectedAgent ? (
            <>
              {/* Welcome message */}
              {conversation.length === 0 && (
                <div className="message assistant" style={{ marginBottom: 12 }}>
                  {selectedAgent.welcome_message || `Hi! I'm ${selectedAgent.name}. How can I help?`}
                </div>
              )}

              {/* Conversation */}
              <div className="conversation">
                {conversation.map((msg, idx) => (
                  <div key={idx} className={`message ${msg.role}`}>
                    {msg.content}
                    {msg.meta && <div className="message-meta">{msg.meta}</div>}
                  </div>
                ))}
              </div>

              <div style={{ marginTop: 20, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
                <VoiceRecorder agentId={selectedAgent.id} sessionId={sessionId} onResult={handleVoiceResult} />
                {conversation.length > 0 && (
                  <button className="btn btn-secondary" style={{ fontSize: 12 }}
                    onClick={() => setConversation([])}>
                    Clear conversation
                  </button>
                )}
              </div>
            </>
          ) : (
            <div className="empty-state">
              <span className="icon">🤖</span>
              <p>No agents yet. <a href="/agents" style={{ color: 'var(--accent2)' }}>Create one →</a></p>
            </div>
          )}
        </div>

        {/* Intent breakdown */}
        <div className="card">
          <div className="card-title">📊 Intent Breakdown (7 days)</div>
          {analytics?.by_intent && Object.keys(analytics.by_intent).length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {Object.entries(analytics.by_intent)
                .sort((a, b) => b[1] - a[1])
                .map(([intent, count]) => {
                  const total = analytics.total_calls || 1;
                  const pct = Math.round((count / total) * 100);
                  return (
                    <div key={intent}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4, fontSize: 13 }}>
                        <span className={`tag tag-${intent}`}>{intent}</span>
                        <span style={{ color: 'var(--muted)' }}>{count} ({pct}%)</span>
                      </div>
                      <div style={{ background: 'var(--bg3)', borderRadius: 4, height: 6 }}>
                        <div style={{ width: `${pct}%`, background: INTENT_COLORS[intent] || '#6c63ff', height: 6, borderRadius: 4, transition: 'width 0.6s' }} />
                      </div>
                    </div>
                  );
                })}
            </div>
          ) : (
            <div className="empty-state">
              <span className="icon">📭</span>
              <p>No calls yet. Test your agent!</p>
            </div>
          )}

          {analytics?.by_sentiment && (
            <>
              <div className="card-title" style={{ marginTop: 24 }}>😊 Sentiment</div>
              <div style={{ display: 'flex', gap: 10 }}>
                {Object.entries(analytics.by_sentiment).map(([s, count]) => (
                  <div key={s} style={{ flex: 1, background: 'var(--bg3)', borderRadius: 8, padding: '10px', textAlign: 'center' }}>
                    <div style={{ fontSize: 20 }}>{s === 'positive' ? '😊' : s === 'negative' ? '😞' : '😐'}</div>
                    <div style={{ fontWeight: 700 }}>{count}</div>
                    <div style={{ fontSize: 11, color: 'var(--muted)' }}>{s}</div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}