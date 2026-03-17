import { useState, useRef } from 'react';
import { voiceAgentAPI } from '../services/api';

export default function VoiceRecorder({ agentId, sessionId, onResult }) {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [waveAmplitudes, setWaveAmplitudes] = useState([2,4,6,8,6,4,2,4,6,8]);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const animFrameRef = useRef(null);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorderRef.current = new MediaRecorder(stream);
      audioChunksRef.current = [];

      // Waveform
      const audioCtx = new AudioContext();
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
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
        setIsProcessing(true);
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        try {
          const result = await voiceAgentAPI.sendAudio(audioBlob, sessionId || crypto.randomUUID(), agentId);
          onResult(result);
        } catch (err) {
          onResult({ error: err.response?.data?.detail || 'Failed to process voice' });
        } finally {
          setIsProcessing(false);
          setWaveAmplitudes([2,4,6,8,6,4,2,4,6,8]);
        }
      };

      mediaRecorderRef.current.start();
      setIsRecording(true);
    } catch (err) {
      alert('Please allow microphone access');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current.stream.getTracks().forEach(t => t.stop());
      setIsRecording(false);
    }
  };

  return (
    <div className="voice-recorder">
      {isRecording && (
        <div style={{ display:'flex', alignItems:'center', gap:3, height:32 }}>
          {waveAmplitudes.map((amp, i) => (
            <div key={i} style={{ width:3, height:`${Math.min(amp*2,32)}px`, background:'var(--red)', borderRadius:2, transition:'height 0.08s ease' }} />
          ))}
        </div>
      )}
      <button
        className={`record-btn ${isRecording?'recording':''} ${isProcessing?'processing':''}`}
        onClick={isRecording ? stopRecording : startRecording}
        disabled={isProcessing}
      >
        {isProcessing ? '⏳' : isRecording ? '⏹' : '🎤'}
      </button>
      <div style={{ fontSize:12, color:'var(--muted)', textAlign:'center' }}>
        {isProcessing ? 'Processing...' : isRecording ? 'Recording — tap to stop' : 'Tap to speak'}
      </div>
    </div>
  );
}