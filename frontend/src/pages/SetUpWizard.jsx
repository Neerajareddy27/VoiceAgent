import { useState } from 'react';
import api from '../services/api';

export default function SetupWizard({ onComplete }) {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    name: '', email: '', phone: '', business_type: 'restaurant',
  });

  const BUSINESS_TYPES = [
    { value: 'restaurant', label: '🍽️ Restaurant', desc: 'Reservations, orders, menu Q&A' },
    { value: 'clinic', label: '🏥 Clinic', desc: 'Appointments, triage, patient info' },
    { value: 'salon', label: '✂️ Salon', desc: 'Bookings, services, stylist availability' },
    { value: 'general', label: '🏢 Other Business', desc: 'FAQs, inquiries, scheduling' },
  ];

  const handleSubmit = async () => {
    if (!form.name || !form.email) {
      setError('Name and email are required.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await api.post('/api/v1/companies/', form);
      const company = res.data;
      localStorage.setItem('company_api_key', company.api_key);

      // Auto-create a default agent
      await api.post('/api/v1/agents/', {
        company_id: company.id,
        name: `${company.name} Assistant`,
        role: company.business_type,
        language: 'en',
      });

      onComplete(company);
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="wizard-wrap">
      <div className="wizard-card">
        <div className="wizard-icon">🎙️</div>
        <h1 className="wizard-title">Voice Agent Setup</h1>
        <p className="wizard-sub">Get your AI receptionist live in 2 minutes.</p>

        {step === 1 && (
          <>
            <p className="section-title" style={{ fontSize: 14, fontWeight: 600, marginBottom: 16 }}>
              What kind of business are you?
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 24 }}>
              {BUSINESS_TYPES.map(bt => (
                <button
                  key={bt.value}
                  onClick={() => setForm(f => ({ ...f, business_type: bt.value }))}
                  style={{
                    background: form.business_type === bt.value ? 'rgba(108,99,255,0.15)' : 'var(--bg3)',
                    border: `1px solid ${form.business_type === bt.value ? 'var(--accent)' : 'var(--border)'}`,
                    borderRadius: 10,
                    padding: '12px',
                    cursor: 'pointer',
                    color: 'var(--text)',
                    textAlign: 'left',
                  }}
                >
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>{bt.label}</div>
                  <div style={{ fontSize: 11, color: 'var(--muted)' }}>{bt.desc}</div>
                </button>
              ))}
            </div>
            <button className="btn btn-primary" style={{ width: '100%', justifyContent: 'center' }}
              onClick={() => setStep(2)}>
              Continue →
            </button>
          </>
        )}

        {step === 2 && (
          <>
            <div className="form-group">
              <label>Business Name</label>
              <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                placeholder="e.g. Spice Garden Restaurant" />
            </div>
            <div className="form-group">
              <label>Email</label>
              <input type="email" value={form.email} onChange={e => setForm(f => ({ ...f, email: e.target.value }))}
                placeholder="owner@yourbusiness.com" />
            </div>
            <div className="form-group">
              <label>Phone (optional)</label>
              <input value={form.phone} onChange={e => setForm(f => ({ ...f, phone: e.target.value }))}
                placeholder="+91 98765 43210" />
            </div>

            {error && <p style={{ color: 'var(--red)', fontSize: 13, marginBottom: 12 }}>{error}</p>}

            <div style={{ display: 'flex', gap: 10 }}>
              <button className="btn btn-secondary" onClick={() => setStep(1)}>← Back</button>
              <button className="btn btn-primary" style={{ flex: 1, justifyContent: 'center' }}
                onClick={handleSubmit} disabled={loading}>
                {loading ? '⏳ Setting up...' : '🚀 Launch My Agent'}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}