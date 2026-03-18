/**
 * useAudioPlayer — Speech-to-Speech audio playback hook.
 *
 * How autoplay is solved:
 *   The user clicks the mic button → startRecording() calls unlockAudio()
 *   SYNCHRONOUSLY before any await. This creates/resumes the AudioContext
 *   while the browser still counts it as a "user gesture", permanently
 *   unlocking it. When the response comes back seconds later, playAudio()
 *   uses the already-unlocked context → plays instantly with no prompt.
 *
 * Returns:
 *   playAudio(url)  — play a /audio/xxx.mp3 URL
 *   unlockAudio()   — call inside mic click handler to unlock AudioContext
 *   stopAudio()     — stop whatever is playing
 *   playPending()   — play the pending URL (tap-to-play fallback)
 *   isPlaying       — bool (true while audio is playing)
 *   pendingAudioUrl — string|null (set only if autoplay still fails)
 */

import { useState, useRef, useCallback } from 'react';

export function useAudioPlayer() {
  const [isPlaying, setIsPlaying]     = useState(false);   // ← fixed: was setPaying (typo)
  const [pendingAudioUrl, setPending] = useState(null);

  const audioCtxRef   = useRef(null);   // WebAudio context (unlocked on mic click)
  const sourceNodeRef = useRef(null);   // current BufferSourceNode
  const audioElemRef  = useRef(null);   // fallback <Audio> element

  /** Call synchronously inside a click handler to unlock AudioContext. */
  const unlockAudio = useCallback(() => {
    try {
      if (!audioCtxRef.current) {
        audioCtxRef.current = new (window.AudioContext || window.webkitAudioContext)();
      }
      if (audioCtxRef.current.state === 'suspended') {
        audioCtxRef.current.resume();
      }
    } catch (e) {
      console.warn('[audio] unlock failed:', e.message);
    }
  }, []);

  const _stopCurrent = useCallback(() => {
    if (sourceNodeRef.current) {
      try { sourceNodeRef.current.stop(); } catch (_) {}
      sourceNodeRef.current = null;
    }
    if (audioElemRef.current) {
      audioElemRef.current.pause();
      audioElemRef.current = null;
    }
  }, []);

  /** Play a URL. Uses WebAudio if context is unlocked, else <Audio> fallback. */
  const playAudio = useCallback(async (audioUrl) => {
    if (!audioUrl) return;

    _stopCurrent();
    setIsPlaying(true);   // ← fixed
    setPending(null);

    // ── Path 1: WebAudio API (bypasses autoplay block because context was
    //            unlocked synchronously inside the original mic click) ─────
    if (audioCtxRef.current) {
      try {
        if (audioCtxRef.current.state === 'suspended') {
          await audioCtxRef.current.resume();
        }
        const res     = await fetch(audioUrl);
        if (!res.ok) throw new Error(`HTTP ${res.status} for ${audioUrl}`);
        const buf     = await res.arrayBuffer();
        const decoded = await audioCtxRef.current.decodeAudioData(buf);
        const src     = audioCtxRef.current.createBufferSource();
        src.buffer    = decoded;
        src.connect(audioCtxRef.current.destination);
        sourceNodeRef.current = src;
        src.onended = () => {
          setIsPlaying(false);   // ← fixed
          sourceNodeRef.current = null;
        };
        src.start(0);
        return;                  // success — don't fall through
      } catch (err) {
        console.warn('[audio] WebAudio path failed:', err.message);
        setIsPlaying(false);   // ← fixed
      }
    }

    // ── Path 2: <Audio> element fallback ──────────────────────────────────
    try {
      const audio = new Audio(audioUrl);
      audioElemRef.current = audio;
      audio.onended = () => {
        setIsPlaying(false);   // ← fixed
        audioElemRef.current = null;
      };
      audio.onerror = () => {
        setIsPlaying(false);   // ← fixed
        audioElemRef.current = null;
      };
      setIsPlaying(true);   // ← fixed (reset after WebAudio fail)
      await audio.play();
    } catch (err) {
      setIsPlaying(false);   // ← fixed
      if (err.name === 'NotAllowedError') {
        // Still blocked — show tap-to-play button as absolute last resort
        setPending(audioUrl);
      } else {
        console.error('[audio] <Audio>.play() failed:', err.message);
      }
    }
  }, [_stopCurrent]);

  const playPending = useCallback(async () => {
    if (!pendingAudioUrl) return;
    const url = pendingAudioUrl;
    setPending(null);
    await playAudio(url);
  }, [pendingAudioUrl, playAudio]);

  const stopAudio = useCallback(() => {
    _stopCurrent();
    setIsPlaying(false);   // ← fixed
    setPending(null);
  }, [_stopCurrent]);

  return { playAudio, unlockAudio, playPending, stopAudio, isPlaying, pendingAudioUrl };
}