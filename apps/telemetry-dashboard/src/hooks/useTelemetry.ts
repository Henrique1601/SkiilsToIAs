import { useCallback, useEffect, useState } from "react";
import type { DashboardPayload, DashboardSettings, DataMode } from "../types";

export type StreamState = "sse" | "polling" | "error";

const API_BASE =
  typeof window !== "undefined" &&
  (window.location.hostname === "tauri.localhost" ||
    window.location.protocol === "tauri:" ||
    "__TAURI_INTERNALS__" in window)
    ? "http://127.0.0.1:8765"
    : "";

export function useTelemetry(mode: DataMode) {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [streamState, setStreamState] = useState<StreamState>("sse");
  const [error, setError] = useState<string | null>(null);

  const fetchSnapshot = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/dashboard?mode=${mode}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = (await res.json()) as DashboardPayload;
      setData(json);
      setError(null);
      setLoading(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao conectar na API local");
      setLoading(false);
      setStreamState("error");
    }
  }, [mode]);

  useEffect(() => {
    setLoading(true);
    let closed = false;
    let pollTimer: number | undefined;
    let es: EventSource | null = null;

    const startPolling = () => {
      if (closed || pollTimer !== undefined) return;
      setStreamState("polling");
      fetchSnapshot();
      pollTimer = window.setInterval(fetchSnapshot, 5000);
    };

    try {
      es = new EventSource(`${API_BASE}/api/stream?mode=${mode}`);
      es.onopen = () => {
        if (!closed) {
          setStreamState("sse");
          setError(null);
        }
      };
      es.onmessage = (evt) => {
        if (closed) return;
        try {
          const parsed = JSON.parse(evt.data) as DashboardPayload;
          setData(parsed);
          setLoading(false);
          setError(null);
          setStreamState("sse");
        } catch {
          // ignore malformed chunk
        }
      };
      es.onerror = () => {
        if (es) {
          es.close();
          es = null;
        }
        startPolling();
      };
    } catch {
      startPolling();
    }

    return () => {
      closed = true;
      if (es) es.close();
      if (pollTimer !== undefined) window.clearInterval(pollTimer);
    };
  }, [mode, fetchSnapshot]);

  const saveSettings = useCallback(
    async (partial: Partial<DashboardSettings>) => {
      const res = await fetch(`${API_BASE}/api/settings`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(partial),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await fetchSnapshot();
    },
    [fetchSnapshot]
  );

  return { data, loading, streamState, error, refresh: fetchSnapshot, saveSettings };
}
