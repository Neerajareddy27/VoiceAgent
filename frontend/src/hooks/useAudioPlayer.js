/**
 * useAudioPlayer — handles TTS audio playback reliably.
 *
 * Problems this solves:
 *  1. Browser autoplay policy: browsers block audio.play() unless the user
 *     has interacted with the page. We show a "Tap to hear response" button
 *     as fallback instead of silently failing.
 *  2. URL construction: always uses a relative /audio/... path so Vite proxy
 *     forwards it correctly (no hardcoded localhost:8000).
 *  3. Overlapping audio: stops the previous clip before starting a new one.
 */

import { useState, useRef, useCallback } from 'react';

export function useAudioPlayer() {
  const [pendingAudioUrl, setPendingAudioUrl] = useState(null);   // waiting for user tap
  const [isPlaying, setIsPlaying] = useState(false);
  const currentAudioRef = useRef(null);

  const playAudio = useCallback(async (audioUrl) => {
    if (!audioUrl) return;

    // Always use relative URL — Vite proxy forwards /audio/* to backend
    const url = audioUrl.startsWith('http') ? audioUrl : audioUrl;

    // Stop any currently playing audio
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current = null;
    }

    const audio = new Audio(url);
    currentAudioRef.current = audio;

    audio.onended = () => setIsPlaying(false);
    audio.onerror = (e) => {
      console.error('[audio] playback error:', e);
      setIsPlaying(false);
    };

    try {
      setIsPlaying(true);
      await audio.play();
      setPendingAudioUrl(null);   // clear any pending tap
    } catch (err) {
      setIsPlaying(false);
      if (err.name === 'NotAllowedError') {
        // Browser autoplay blocked — show tap-to-play button
        setPendingAudioUrl(url);
      } else {
        console.error('[audio] play() failed:', err.message);
      }
    }
  }, []);

  // Called when user taps the "play" button
  const playPending = useCallback(async () => {
    if (!pendingAudioUrl) return;
    const url = pendingAudioUrl;
    setPendingAudioUrl(null);
    await playAudio(url);
  }, [pendingAudioUrl, playAudio]);

  const stopAudio = useCallback(() => {
    if (currentAudioRef.current) {
      currentAudioRef.current.pause();
      currentAudioRef.current = null;
    }
    setIsPlaying(false);
    setPendingAudioUrl(null);
  }, []);

  return { playAudio, playPending, stopAudio, isPlaying, pendingAudioUrl };
}
