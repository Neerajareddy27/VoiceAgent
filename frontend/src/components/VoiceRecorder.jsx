import { useState, useRef } from 'react';
import { voiceAgentAPI } from '../services/api';

/**
 * VoiceRecorder — Speech-to-Speech mode.
 *
 * Props:
 *   agentId      string
 *   sessionId    string
 *   onResult     fn(result)   called with backend JSON response
 *   onStatus     fn(status)   called with 'recording'|'processing'|'idle'
 *   unlockAudio  fn()         must be called inside click to unlock AudioContext
 *   disabled     bool         true while agent is speaking
 */
export default function VoiceRecorder({ agentId, sessionId, onResult, onStatus, unlockAudio, disabled }) {
  const [isRecording, setIsRecording]       = useState(false);
  const [isProcessing, setIsProcessing]     = useState(false);
  const [waveAmplitudes, setWaveAmplitudes] = useState([2,4,6,8,6,4,2,4,6,8]);

  const mediaRecorderRef = useRef(null);
  const audioChunksRef   = useRef([]);
  const animFrameRef     = useRef(null);

  const startRecording = async () => {
    // MUST run synchronously before any await — this is the user gesture window
    if (unlockAudio) unlockAudio();

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorderRef.current = new MediaRecorder(stream);
      audioChunksRef.current   = [];

      // Waveform visualisation
      const ctx      = new AudioContext();
      const source   = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 32;
      source.connect(analyser);
      const animate = () => {
        const data = new Uint8Array(analyser.frequencyBinCount);
        analyser.getByteFrequencyData(data);
        setWaveAmplitudes(Array.from(data.slice(0,10)).map(v => Math.max(2, v/12)));
        animFrameRef.current = requestAnimationFrame(animate);
      };
      animate();

      mediaRecorderRef.current.ondataavailable = e => audioChunksRef.current.push(e.data);

      mediaRecorderRef.current.onstop = async () => {
        cancelAnimationFrame(animFrameRef.current);
        setWaveAmplitudes([2,4,6,8,6,4,2,4,6,8]);

        // Tell parent we are now processing (shows "Thinking..." state)
        setIsProcessing(true);
        if (onStatus) onStatus('processing');

        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        try {
          const result = await voiceAgentAPI.sendAudio(
            audioBlob,
            sessionId || crypto.randomUUID(),
            agentId
          );
          onResult(result);
        } catch (err) {
          onResult({ error: err.response?.data?.detail || 'Failed to process voice' });
        } finally {
          setIsProcessing(false);
          if (onStatus) onStatus('idle');
        }
      };

      mediaRecorderRef.current.start();
      setIsRecording(true);
      if (onStatus) onStatus('recording');

    } catch (err) {
      alert('Please allow microphone access.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current.stream.getTracks().forEach(t => t.stop());
      setIsRecording(false);
    }
  };

  const isDisabled = disabled || isProcessing;

  let btnIcon  = '🎤';
  let btnClass = '';
  let label    = 'Tap to speak';

  if (isProcessing)    { btnIcon = '⏳'; btnClass = 'processing'; label = 'Thinking...'; }
  else if (disabled)   { btnIcon = '🔊'; btnClass = 'processing'; label = 'Agent speaking...'; }
  else if (isRecording){ btnIcon = '⏹'; btnClass = 'recording';  label = 'Tap to stop'; }

  return (
    <div className="voice-recorder">
      {isRecording && (
        <div style={{ display:'flex', alignItems:'center', gap:3, height:32 }}>
          {waveAmplitudes.map((amp, i) => (
            <div key={i} style={{
              width:3, height:`${Math.min(amp*2,32)}px`,
              background:'var(--red)', borderRadius:2,
              transition:'height 0.08s ease',
            }}/>
          ))}
        </div>
      )}

      <button
        className={`record-btn ${btnClass}`}
        onClick={isRecording ? stopRecording : startRecording}
        disabled={isDisabled}
        title={label}
      >
        {btnIcon}
      </button>

      <div style={{ fontSize:12, color:'var(--muted)', textAlign:'center' }}>
        {label}
      </div>
    </div>
  );
}