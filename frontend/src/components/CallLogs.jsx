import { useState, useEffect } from 'react';
import api from '../services/api';

/**
 * CallLogs component — shows recent call history for a given agent.
 * Used inside AgentDashboard as a sidebar widget.
 * Props:
 *   agentId  (string|null) — filters logs to this agent when provided
 */
export default function CallLogs({ agentId }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadLogs();
    // Refresh every 30 seconds while component is mounted
    const timer = setInterval(loadLogs, 30000);
    return () => clearInterval(timer);
  }, [agentId]);

  const loadLogs = async () => {
    setLoading(true);
    try {
      const params = { limit: 20 };
      if (agentId) params.agent_id = agentId;
      const res = await api.get('/api/v1/calls/', { params });
      setLogs(res.data);
    } catch (err) {
      console.error('Failed to load call logs:', err);
    } finally {
      setLoading(false);
    }
  };

  const INTENT_EMOJI = {
    booking: '📅',
    inquiry: '❓',
    order: '🛒',
    cancellation: '❌',
    complaint: '⚠️',
    general: '💬',
  };

  const SENTIMENT_COLOR = {
    positive: '#22c55e',
    negative: '#ef4444',
    neutral: '#64748b',
  };

  if (loading && logs.length === 0) {
    return <p style={{ color: '#64748b', fontSize: 13 }}>Loading...</p>;
  }

  if (logs.length === 0) {
    return (
      <div style={{ color: '#64748b', fontSize: 13, textAlign: 'center', padding: '20px 0' }}>
        No calls yet today.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {logs.map((log) => (
        <div
          key={log.id}
          style={{
            background: '#22263a',
            border: '1px solid #2d3148',
            borderRadius: 8,
            padding: '10px 12px',
            fontSize: 13,
          }}
        >
          {/* Intent + sentiment row */}
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <span>
              {INTENT_EMOJI[log.intent] || '💬'}{' '}
              <span style={{ fontWeight: 600, textTransform: 'capitalize' }}>
                {log.intent || 'general'}
              </span>
            </span>
            <span
              style={{
                fontSize: 11,
                fontWeight: 600,
                color: SENTIMENT_COLOR[log.sentiment] || '#64748b',
                textTransform: 'capitalize',
              }}
            >
              {log.sentiment || 'neutral'}
            </span>
          </div>

          {/* Caller transcript preview */}
          {log.caller_transcript && (
            <div
              style={{
                color: '#94a3b8',
                fontSize: 12,
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                marginBottom: 4,
              }}
              title={log.caller_transcript}
            >
              🗣 {log.caller_transcript}
            </div>
          )}

          {/* Time + duration */}
          <div style={{ color: '#475569', fontSize: 11 }}>
            {log.created_at
              ? new Date(log.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
              : ''}
            {log.duration_seconds ? ` · ${log.duration_seconds.toFixed(1)}s` : ''}
          </div>
        </div>
      ))}
    </div>
  );
}
