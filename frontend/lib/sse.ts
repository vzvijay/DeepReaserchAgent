import { useEffect, useRef, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export interface AgentEvent {
  event: string;
  data: Record<string, unknown>;
}

export function useSSE(runId: string | null) {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [done, setDone] = useState(false);
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!runId) return;
    setEvents([]);
    setDone(false);
    const es = new EventSource(`${API_BASE}/api/research/${runId}/stream`);
    esRef.current = es;

    es.onmessage = (e) => {
      const parsed: AgentEvent = JSON.parse(e.data);
      setEvents((prev) => [...prev, parsed]);
      if (parsed.event === "report.completed" || parsed.event === "run.error") {
        setDone(true);
        es.close();
      }
    };

    es.onerror = () => {
      setDone(true);
      es.close();
    };

    return () => {
      es.close();
    };
  }, [runId]);

  return { events, done };
}
