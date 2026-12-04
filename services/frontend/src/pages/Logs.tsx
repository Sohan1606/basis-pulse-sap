import { useEffect, useRef, useState } from "react";
import api from "../api";
import { Incident, LogEventItem } from "../types";
import { AuthenticityBadge, SeverityBadge, Spinner, fmtTime } from "../components";

export default function Logs() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [events, setEvents] = useState<LogEventItem[]>([]);
  const [filter, setFilter] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const { data } = await api.get("/incidents", { params: { limit: 100 } });
        setIncidents(data.items);
        const all: LogEventItem[] = [];
        for (const inc of data.items.slice(0, 25)) {
          const d = await api.get(`/incidents/${inc.id}`);
          if (d.data.events) all.push(...d.data.events);
        }
        all.sort((a, b) => new Date(b.received_at).getTime() - new Date(a.received_at).getTime());
        setEvents(all.slice(0, 200));
      } catch {
        /* ignore transient errors while polling */
      }
    };
    load();
    const t = setInterval(load, 8000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events.length]);

  const visible = events.filter((e) =>
    !filter || e.message.toLowerCase().includes(filter.toLowerCase()) || (e.error_code || "").includes(filter)
  );

  return (
    <div>
      <h1 className="page-title">Live Logs</h1>
      <p className="page-sub">
        Log events ingested by the backend (also shipped to Grafana Loki via Alloy). Simulated SAP events are always labelled.
      </p>
      <div className="row" style={{ marginBottom: 14 }}>
        <input placeholder="Filter text or error code…" value={filter} onChange={(e) => setFilter(e.target.value)} style={{ maxWidth: 360 }} />
        <span className="small muted">{visible.length} events shown</span>
      </div>
      {!events.length ? <Spinner /> : (
        <div className="card" style={{ padding: 0, maxHeight: "70vh", overflowY: "auto" }}>
          {visible.map((e) => (
            <div className="log-line" key={e.id}>
              <span className="ts">{fmtTime(e.received_at)}</span>
              <SeverityBadge severity={e.severity} /> <AuthenticityBadge value={e.authenticity} />{" "}
              <span className="mono" style={{ color: "var(--accent-2)" }}>{e.error_code || "EVENT"}</span>{" "}
              {e.message}
            </div>
          ))}
          <div ref={bottomRef} />
        </div>
      )}
    </div>
  );
}
