import { useState, useEffect } from 'react';
import api from '../services/api';

export default function AgentSetup({ company }) {
  const [agents, setAgents] = useState([]);
  const [creating, setCreating] = useState(false);
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    name: '', role: company.business_type || 'general',
    persona: '', custom_instructions: '',
    welcome_message: '', language: 'en',
  });

  const LANGUAGES = [
    { code: 'en', label: 'English' },
    { code: 'ta', label: 'Tamil' },
    { code: 'hi', label: 'Hindi' },
    { code: 'te', label: 'Telugu' },
    { code: 'kn', label: 'Kannada' },
    { code: 'ml', label: 'Malayalam' },
  ];

  useEffect(() => { loadAgents(); }, []);

  const loadAgents = async () => {
    const res = await api.get('/api/v1/agents/', { params: { company_id: company.id } });
    setAgents(res.data);
  };

  const handleCreate = async () => {
    if (!form.name) return alert('Agent name is required');
    setLoading(true);
    try {
      await api.post('/api/v1/agents/', { ...form, company_id: company.id });
      setCreating(false);
      setForm({ name: '', role: company.business_type || 'general', persona: '', custom_instructions: '', welcome_message: '', language: 'en' });
      loadAgents();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create agent');
    } finally {
      setLoading(false);
    }
  };

  const toggleActive = async (agent) => {
    await api.patch(`/api/v1/agents/${agent.id}`, { is_active: !agent.is_active });
    loadAgents();
  };

  const deleteAgent = async (id) => {
    if (!confirm('Delete this agent?')) return;
    await api.delete(`/api/v1/agents/${id}`);
    loadAgents();
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Agents</h1>
          <p className="page-subtitle">Configure your AI voice agents</p>
        </div>
        <button className="btn btn-primary" onClick={() => setCreating(!creating)}>
          {creating ? '✕ Cancel' : '+ New Agent'}
        </button>
      </div>

      {/* Create Form */}
      {creating && (
        <div className="card" style={{ marginBottom: 24 }}>
          <div className="section-title">New Agent</div>
          <div className="grid-2">
            <div className="form-group">
              <label>Agent Name</label>
              <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                placeholder="e.g. Priya - Booking Agent" />
            </div>
            <div className="form-group">
              <label>Role</label>
              <select value={form.role} onChange={e => setForm(f => ({ ...f, role: e.target.value }))}>
                <option value="restaurant">Restaurant</option>
                <option value="clinic">Clinic</option>
                <option value="salon">Salon</option>
                <option value="general">General</option>
              </select>
            </div>
            <div className="form-group">
              <label>Language</label>
              <select value={form.language} onChange={e => setForm(f => ({ ...f, language: e.target.value }))}>
                {LANGUAGES.map(l => <option key={l.code} value={l.code}>{l.label}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>Persona (optional)</label>
              <input value={form.persona} onChange={e => setForm(f => ({ ...f, persona: e.target.value }))}
                placeholder="e.g. Friendly, energetic, speaks formally" />
            </div>
          </div>
          <div className="form-group">
            <label>Welcome Message</label>
            <input value={form.welcome_message} onChange={e => setForm(f => ({ ...f, welcome_message: e.target.value }))}
              placeholder={`Hello! Thank you for calling ${company.name}. How can I help you?`} />
          </div>
          <div className="form-group">
            <label>Custom Instructions (optional)</label>
            <textarea value={form.custom_instructions} onChange={e => setForm(f => ({ ...f, custom_instructions: e.target.value }))}
              placeholder="Any extra rules or info for this agent... e.g. 'Always upsell the family combo', 'Last slot is 8 PM'" />
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button className="btn btn-secondary" onClick={() => setCreating(false)}>Cancel</button>
            <button className="btn btn-primary" onClick={handleCreate} disabled={loading}>
              {loading ? '⏳ Creating...' : '🤖 Create Agent'}
            </button>
          </div>
        </div>
      )}

      {/* Agent List */}
      {agents.length === 0 ? (
        <div className="empty-state">
          <span className="icon">🤖</span>
          <p>No agents yet. Create your first one!</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {agents.map(agent => (
            <div className="card" key={agent.id} style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
              <div style={{ fontSize: 32 }}>
                {{ restaurant: '🍽️', clinic: '🏥', salon: '✂️', general: '🏢' }[agent.role] || '🤖'}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, marginBottom: 4 }}>{agent.name}</div>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <span className="tag tag-booking">{agent.role}</span>
                  <span className={`tag ${agent.is_active ? 'tag-active' : 'tag-general'}`}>
                    {agent.is_active ? '● active' : '○ paused'}
                  </span>
                  <span className="tag tag-general">{agent.language}</span>
                </div>
                <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 6 }}>
                  ID: {agent.id}
                </div>
              </div>
              <div style={{ display: 'flex', gap: 8 }}>
                <button className="btn btn-secondary" onClick={() => toggleActive(agent)}>
                  {agent.is_active ? '⏸ Pause' : '▶ Resume'}
                </button>
                <button className="btn btn-danger" onClick={() => deleteAgent(agent.id)}>
                  🗑
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}