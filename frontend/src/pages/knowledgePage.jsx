import { useState, useEffect } from 'react';
import api from '../services/api';

export default function KnowledgePage({ company }) {
  const [agents, setAgents] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState('');
  const [docs, setDocs] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [tab, setTab] = useState('file');   // 'file' or 'text'
  const [textForm, setTextForm] = useState({ title: '', content: '', doc_type: 'faq' });

  useEffect(() => {
    api.get('/api/v1/agents/', { params: { company_id: company.id } })
      .then(r => { setAgents(r.data); if (r.data[0]) setSelectedAgent(r.data[0].id); });
  }, []);

  useEffect(() => {
    if (selectedAgent) loadDocs();
  }, [selectedAgent]);

  const loadDocs = async () => {
    const res = await api.get(`/api/v1/knowledge/${selectedAgent}`);
    setDocs(res.data);
  };

  const handleFileUpload = async (e) => {
    const files = Array.from(e.target.files);
    if (!files.length || !selectedAgent) return;

    setUploading(true);
    const fd = new FormData();
    fd.append('agent_id', selectedAgent);
    fd.append('doc_type', 'faq');
    files.forEach(f => fd.append('files', f));

    try {
      await api.post('/api/v1/knowledge/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      loadDocs();
      e.target.value = '';
    } catch (err) {
      alert(err.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleTextSubmit = async () => {
    if (!textForm.title || !textForm.content) return alert('Title and content required');
    setUploading(true);
    const fd = new FormData();
    fd.append('agent_id', selectedAgent);
    fd.append('title', textForm.title);
    fd.append('content', textForm.content);
    fd.append('doc_type', textForm.doc_type);
    try {
      await api.post('/api/v1/knowledge/text', fd);
      setTextForm({ title: '', content: '', doc_type: 'faq' });
      loadDocs();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to save');
    } finally {
      setUploading(false);
    }
  };

  const deleteDoc = async (docId) => {
    if (!confirm('Delete this document?')) return;
    await api.delete(`/api/v1/knowledge/doc/${docId}`);
    loadDocs();
  };

  const DOC_TYPE_ICONS = { menu: '🍽️', faq: '❓', policy: '📋', schedule: '📅' };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Knowledge Base</h1>
          <p className="page-subtitle">Upload docs your agent will use to answer questions</p>
        </div>
      </div>

      {/* Agent selector */}
      <div className="form-group" style={{ maxWidth: 300, marginBottom: 24 }}>
        <label>Agent</label>
        <select value={selectedAgent} onChange={e => setSelectedAgent(e.target.value)}>
          {agents.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
        </select>
      </div>

      {/* Upload tabs */}
      {selectedAgent && (
        <div className="card" style={{ marginBottom: 24 }}>
          <div style={{ display: 'flex', gap: 12, marginBottom: 20 }}>
            {['file', 'text'].map(t => (
              <button key={t} className={`btn ${tab === t ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setTab(t)}>
                {t === 'file' ? '📁 Upload File' : '✏️ Paste Text'}
              </button>
            ))}
          </div>

          {tab === 'file' && (
            <div>
              <p style={{ color: 'var(--muted)', fontSize: 13, marginBottom: 12 }}>
                Supports: <strong>.txt</strong>, <strong>.pdf</strong> — menus, FAQs, policies, hours, etc.
              </p>
              <label style={{
                display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                border: '2px dashed var(--border)', borderRadius: 12, padding: '40px 20px',
                cursor: 'pointer', color: 'var(--muted)', gap: 8,
              }}>
                <span style={{ fontSize: 32 }}>📂</span>
                <span>{uploading ? '⏳ Uploading...' : 'Click to upload files'}</span>
                <input type="file" accept=".txt,.pdf" multiple onChange={handleFileUpload}
                  style={{ display: 'none' }} disabled={uploading} />
              </label>
            </div>
          )}

          {tab === 'text' && (
            <div>
              <div className="grid-2">
                <div className="form-group">
                  <label>Title</label>
                  <input value={textForm.title} onChange={e => setTextForm(f => ({ ...f, title: e.target.value }))}
                    placeholder="e.g. Restaurant Menu, Opening Hours" />
                </div>
                <div className="form-group">
                  <label>Type</label>
                  <select value={textForm.doc_type} onChange={e => setTextForm(f => ({ ...f, doc_type: e.target.value }))}>
                    <option value="faq">FAQ</option>
                    <option value="menu">Menu</option>
                    <option value="policy">Policy</option>
                    <option value="schedule">Schedule</option>
                  </select>
                </div>
              </div>
              <div className="form-group">
                <label>Content</label>
                <textarea rows={8} value={textForm.content} onChange={e => setTextForm(f => ({ ...f, content: e.target.value }))}
                  placeholder="Paste your menu, FAQ, business hours, service list, etc. here..." />
              </div>
              <button className="btn btn-primary" onClick={handleTextSubmit} disabled={uploading}>
                {uploading ? '⏳ Saving...' : '💾 Save to Knowledge Base'}
              </button>
            </div>
          )}
        </div>
      )}

      {/* Document list */}
      <div className="card">
        <div className="card-title">Uploaded Documents ({docs.length})</div>
        {docs.length === 0 ? (
          <div className="empty-state">
            <span className="icon">📭</span>
            <p>No documents yet. Upload to make your agent smarter!</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Type</th><th>Filename</th><th>Preview</th><th>Added</th><th></th>
                </tr>
              </thead>
              <tbody>
                {docs.map(doc => (
                  <tr key={doc.id}>
                    <td><span className="tag tag-general">{DOC_TYPE_ICONS[doc.doc_type] || '📄'} {doc.doc_type}</span></td>
                    <td>{doc.filename}</td>
                    <td style={{ maxWidth: 300, color: 'var(--muted)', fontSize: 12 }}>{doc.preview}</td>
                    <td style={{ color: 'var(--muted)' }}>{new Date(doc.created_at).toLocaleDateString()}</td>
                    <td>
                      <button className="btn btn-danger" onClick={() => deleteDoc(doc.id)}>🗑</button>
                    </td>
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