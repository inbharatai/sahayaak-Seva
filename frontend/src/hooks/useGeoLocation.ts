'use client';

import { useState, useCallback, useEffect } from 'react';

interface GeoState {
  coords: string;        // "lat,lng" string
  accuracy: number;       // meters
  loading: boolean;
  error: string;
}

export function useGeoLocation(autoRequest = true) {
  const [state, setState] = useState<GeoState>({
    coords: '',
    accuracy: 0,
    loading: false,
    error: '',
  });

  const request = useCallback(() => {
    if (typeof window === 'undefined' || !navigator.geolocation) {
      setState((s) => ({ ...s, error: 'Geolocation not supported', loading: false }));
      return;
    }

    setState((s) => ({ ...s, loading: true, error: '' }));

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setState({
          coords: `${pos.coords.latitude.toFixed(6)},${pos.coords.longitude.toFixed(6)}`,
          accuracy: Math.round(pos.coords.accuracy),
          loading: false,
          error: '',
        });
      },
      (err) => {
        let msg = 'Location unavailable';
        if (err.code === 1) msg = 'Location permission denied';
        else if (err.code === 3) msg = 'Location request timed out';
        setState((s) => ({ ...s, loading: false, error: msg }));
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 },
    );
  }, []);

  useEffect(() => {
    if (autoRequest) request();
  }, [autoRequest, request]);

  return { ...state, retry: request };
}
