import React, { createContext, useContext, useEffect, useState } from "react";
import { API_BASE_URL, tokenStorage } from "../api/client";
import { useAuth } from "./AuthContext";
import type { StreamEvent } from "../types";

interface StreamContextValue {
  connected: boolean;
  events: StreamEvent[];
  latestEvent: StreamEvent | null;
}

const StreamContext = createContext<StreamContextValue>({
  connected: false,
  events: [],
  latestEvent: null,
});

export const StreamProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [connected, setConnected] = useState(false);
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [latestEvent, setLatestEvent] = useState<StreamEvent | null>(null);

  useEffect(() => {
    if (!user) {
      setConnected(false);
      return;
    }
    const token = tokenStorage.getAccess();
    if (!token) return;

    const url = `${API_BASE_URL}/stream/events?token=${encodeURIComponent(token)}`;
    const source = new EventSource(url);

    source.onopen = () => setConnected(true);
    source.onerror = () => setConnected(false);
    source.onmessage = (e) => {
      try {
        const parsed: StreamEvent = JSON.parse(e.data);
        if (parsed.event === "connected") {
          setConnected(true);
          return;
        }
        setLatestEvent(parsed);
        setEvents((prev) => [parsed, ...prev].slice(0, 25));
      } catch {
        // ignore keepalive/unparseable
      }
    };

    return () => {
      source.close();
      setConnected(false);
    };
  }, [user]);

  return (
    <StreamContext.Provider value={{ connected, events, latestEvent }}>
      {children}
    </StreamContext.Provider>
  );
};

export function useStream() {
  return useContext(StreamContext);
}
