import { useEffect, useState } from "react";
import api from "../api";
import { StatCard, Spinner } from "../components";

interface Health {
  status: string;
  service: string;
  version: string;
  time: string;
  database: string;
  ai: { enabled: boolean; available: boolean; method: string };
}

export default function Infrastructure() {
  const [health, setHealth] = useState<Health | null>(null);
  const [sim, setSim] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const h = await api.get<Health>("/health");
        setHealth(h.data);
      } catch (e: any) {
        setError(e.response?.data?.detail || "Backend health check failed");
      }
    };
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, []);

  if (error) return <div className="alert error">{error}</div>;
  if (!health) return <Spinner />;

  return (
    <div>
      <h1 className="page-title">Infrastructure Health</h1>
      <p className="page-sub">Genuine local infrastructure state (GENUINE_LOCAL_INFRA). Values come from live backend endpoints.</p>
      <div className="grid cols-4" style={{ marginBottom: 16 }}>
        <StatCard label="Backend API" value={health.status.toUpperCase()} accent={health.status === "ok" ? "var(--ok)" : "var(--danger)"} hint={health.version} />
        <StatCard label="PostgreSQL" value={health.database.toUpperCase()} accent={health.database === "up" ? "var(--ok)" : "var(--danger)"} />
        <StatCard label="AI layer" value={health.ai.available ? "OLLAMA_LOCAL" : "DETERMINISTIC_FALLBACK"} accent={health.ai.available ? "var(--accent-2)" : "var(--warn)"} hint={health.ai.enabled ? "AI enabled" : "AI disabled"} />
        <StatCard label="Checked at" value={new Date(health.time).toLocaleTimeString()} />
      </div>

      <div className="grid cols-2">
        <div className="card">
          <h3>Service endpoints (localhost)</h3>
          <table>
            <tbody>
              <tr><td className="mono">Dashboard</td><td><a href="http://localhost:8080" target="_blank" rel="noreferrer">http://localhost:8080</a></td></tr>
              <tr><td className="mono">Backend API</td><td><a href="http://localhost:8000/api/v1/health" target="_blank" rel="noreferrer">http://localhost:8000/api/v1/health</a></td></tr>
              <tr><td className="mono">API docs (OpenAPI)</td><td><a href="http://localhost:8000/api/v1/docs" target="_blank" rel="noreferrer">http://localhost:8000/api/v1/docs</a></td></tr>
              <tr><td className="mono">Prometheus metrics</td><td><a href="http://localhost:8000/metrics" target="_blank" rel="noreferrer">http://localhost:8000/metrics</a></td></tr>
              <tr><td className="mono">Grafana OSS</td><td><a href="http://localhost:3000" target="_blank" rel="noreferrer">http://localhost:3000</a></td></tr>
              <tr><td className="mono">Prometheus UI</td><td><a href="http://localhost:9090" target="_blank" rel="noreferrer">http://localhost:9090</a></td></tr>
            </tbody>
          </table>
        </div>
        <div className="card">
          <h3>Architecture notes</h3>
          <ul style={{ lineHeight: 1.7, paddingLeft: 18, margin: 0 }}>
            <li>PostgreSQL runs on an internal Docker network with <strong>no published port</strong>.</li>
            <li>All host-exposed ports are bound to <span className="mono">127.0.0.1</span> only.</li>
            <li>All containers run as <strong>non-root</strong> users with health checks and resource limits.</li>
            <li>Alloy ships container logs to Loki; Prometheus scrapes real <span className="mono">/metrics</span>.</li>
            <li>Simulator output is always labelled <span className="mono">SIMULATED_SAP_ERP_WORKLOAD</span>.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
