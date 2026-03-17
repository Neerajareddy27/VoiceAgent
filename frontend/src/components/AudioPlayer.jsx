/**
 * AudioPlayer — renders a subtle "▶ Tap to hear response" button
 * when browser autoplay is blocked. Invisible when audio plays automatically.
 */
export default function AudioPlayer({ pendingAudioUrl, isPlaying, onPlay, onStop }) {
  if (isPlaying) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--accent2, #a78bfa)' }}>
        <SoundWave />
        <span>Speaking...</span>
        <button
          onClick={onStop}
          style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 16, color: 'var(--muted, #64748b)' }}
          title="Stop audio"
        >⏹</button>
      </div>
    );
  }

  if (pendingAudioUrl) {
    return (
      <button
        onClick={onPlay}
        style={{
          display: 'flex', alignItems: 'center', gap: 8,
          background: 'rgba(108,99,255,0.15)',
          border: '1px solid rgba(108,99,255,0.4)',
          borderRadius: 20, padding: '6px 16px',
          color: 'var(--accent2, #a78bfa)', fontSize: 13,
          cursor: 'pointer', fontWeight: 600,
          animation: 'pulse 1.5s ease-in-out infinite',
        }}
      >
        🔊 Tap to hear response
      </button>
    );
  }

  return null;
}

function SoundWave() {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 2, height: 16 }}>
      {[1, 2, 3, 2, 1].map((h, i) => (
        <div key={i} style={{
          width: 3, height: h * 4,
          background: 'var(--accent2, #a78bfa)',
          borderRadius: 2,
          animation: `soundbar 0.8s ease-in-out ${i * 0.1}s infinite alternate`,
        }} />
      ))}
      <style>{`
        @keyframes soundbar {
          from { transform: scaleY(0.4); opacity: 0.6; }
          to   { transform: scaleY(1.2); opacity: 1; }
        }
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50%       { opacity: 0.7; }
        }
      `}</style>
    </div>
  );
}
