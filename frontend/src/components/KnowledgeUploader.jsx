import { useState } from 'react';
import api from '../services/api';

/**
 * KnowledgeUploader — compact upload widget for use inside AgentDashboard.
 * For the full knowledge management UI, see pages/KnowledgePage.jsx.
 * Props:
 *   agentId   (string) — which agent to upload knowledge for
 *   onSuccess (fn)     — called after a successful upload
 */
export default function KnowledgeUploader({ agentId, onSuccess }) {
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState('');

  const handleFiles = async (e) => {
    const files = Array.from(e.target.files);
    if (!files.length || !agentId) return;

    setUploading(true);
    setMessage('');

    const fd = new FormData();
    fd.append('agent_id', agentId);
    fd.append('doc_type', 'faq');
    files.forEach((f) => fd.append('files', f));

    try {
      const res = await api.post('/api/v1/knowledge/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      const uploaded = res.data.uploaded || [];
      const ok = uploaded.filter((u) => u.status === 'success').length;
      setMessage(`✅ ${ok} file(s) uploaded successfully`);
      e.target.value = '';
      if (onSuccess) onSuccess();
    } catch (err) {
      setMessage('❌ ' + (err.response?.data?.detail || 'Upload failed'));
    } finally {
      setUploading(false);
    }
  };

  const handleTextPaste = async (text, title) => {
    if (!text.trim() || !agentId) return;
    setUploading(true);
    setMessage('');
    const fd = new FormData();
    fd.append('agent_id', agentId);
    fd.append('title', title || 'Pasted Content');
    fd.append('content', text);
    fd.append('doc_type', 'faq');
    try {
      await api.post('/api/v1/knowledge/text', fd);
      setMessage('✅ Text saved to knowledge base');
      if (onSuccess) onSuccess();
    } catch (err) {
      setMessage('❌ ' + (err.response?.data?.detail || 'Save failed'));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {/* File upload */}
      <label
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          background: '#22263a',
          border: '1px dashed #2d3148',
          borderRadius: 8,
          padding: '10px 14px',
          cursor: uploading ? 'not-allowed' : 'pointer',
          color: '#94a3b8',
          fontSize: 13,
          opacity: uploading ? 0.6 : 1,
        }}
      >
        <span style={{ fontSize: 18 }}>📁</span>
        <span>{uploading ? 'Uploading...' : 'Upload .txt or .pdf'}</span>
        <input
          type="file"
          accept=".txt,.pdf"
          multiple
          onChange={handleFiles}
          disabled={uploading}
          style={{ display: 'none' }}
        />
      </label>

      {/* Quick text paste */}
      <QuickPasteBox onSubmit={handleTextPaste} disabled={uploading} />

      {message && (
        <p style={{ fontSize: 12, color: message.startsWith('✅') ? '#22c55e' : '#ef4444', margin: 0 }}>
          {message}
        </p>
      )}
    </div>
  );
}

function QuickPasteBox({ onSubmit, disabled }) {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [text, setText] = useState('');

  const handleSave = () => {
    if (!text.trim()) return;
    onSubmit(text, title || 'Quick Note');
    setText('');
    setTitle('');
    setOpen(false);
  };

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        style={{
          background: 'none',
          border: '1px dashed #2d3148',
          borderRadius: 8,
          padding: '8px 14px',
          color: '#64748b',
          fontSize: 13,
          cursor: 'pointer',
          textAlign: 'left',
        }}
      >
        ✏️ Paste text (menu, hours, FAQ…)
      </button>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      <input
        placeholder="Title (e.g. Menu, Opening Hours)"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        style={{
          background: '#22263a', border: '1px solid #2d3148', borderRadius: 6,
          padding: '8px 10px', color: '#e2e8f0', fontSize: 13,
        }}
      />
      <textarea
        placeholder="Paste content here..."
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={5}
        style={{
          background: '#22263a', border: '1px solid #2d3148', borderRadius: 6,
          padding: '8px 10px', color: '#e2e8f0', fontSize: 13, resize: 'vertical',
        }}
      />
      <div style={{ display: 'flex', gap: 8 }}>
        <button onClick={() => setOpen(false)}
          style={{ background: '#22263a', border: '1px solid #2d3148', borderRadius: 6, padding: '6px 12px', color: '#94a3b8', cursor: 'pointer', fontSize: 12 }}>
          Cancel
        </button>
        <button onClick={handleSave} disabled={disabled || !text.trim()}
          style={{ background: '#6c63ff', border: 'none', borderRadius: 6, padding: '6px 14px', color: 'white', cursor: 'pointer', fontSize: 12, fontWeight: 600, opacity: (!text.trim() || disabled) ? 0.5 : 1 }}>
          Save
        </button>
      </div>
    </div>
  );
}
