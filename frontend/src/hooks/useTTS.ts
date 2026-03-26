'use client';

import { useState, useRef, useCallback } from 'react';
import { voiceAPI } from '@/lib/api';

export function useTTS() {
  const [speaking, setSpeaking] = useState(false);
  const [loading, setLoading] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    setSpeaking(false);
    setLoading(false);
  }, []);

  const speak = useCallback(async (text: string, lang: string = 'en') => {
    stop();
    if (!text.trim()) return;
    setLoading(true);
    try {
      const resp = await voiceAPI.speak(text.slice(0, 2000), lang) as { audio_base64?: string; format?: string };
      if (!resp?.audio_base64) {
        setLoading(false);
        return;
      }
      const binary = atob(resp.audio_base64);
      const bytes = new Uint8Array(binary.length);
      for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
      const blob = new Blob([bytes], { type: resp.format === 'wav' ? 'audio/wav' : 'audio/mpeg' });
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => { setSpeaking(false); URL.revokeObjectURL(url); };
      audio.onerror = () => { setSpeaking(false); URL.revokeObjectURL(url); };
      setLoading(false);
      setSpeaking(true);
      await audio.play();
    } catch {
      setLoading(false);
      setSpeaking(false);
    }
  }, [stop]);

  return { speak, stop, speaking, loading };
}
