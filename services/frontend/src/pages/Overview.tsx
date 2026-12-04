import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../api";
import { Overview } from "../types";
import { AuthenticityBadge, SeverityBadge, Spinner, StatCard, fmtTime } from "../components";
import { useNavigate } from "react-router-dom";

export default function OverviewPage() {
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const load = async () => {
      try {
        const { data } = await api.get<Overview>("/overview");
        setData(data);
      } catch (e: any) {
        setError(e.response?.data?.detail || "Failed to load overview");
      }
    };
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  if (error) return <div className="alert error">{error}</div>;
  if (!data) return <Spinner />;

  const sevData = Object.entries(data.incidents_by_severity).map(([k, v]) => ({ severity: k, count: v }));
  const authData = Object.entries(data.incidents_by_authenticity).map(([k, v]) => ({ authenticity: k, count: v }));

  return (
    <div>
      <h1 className="page-title">Operations Overview</h1>
      <p className="page-sub">
        Live backend data · {fmtTime(data.time)} · Inference: <strong>{data.inference_method}</strong>{" "}
        {data.ai_available ? "(Ollama local model reachable)" : "(deterministic rule engine — no AI API required)"}
      </p>

      <div className="grid cols-4" style={{ marginBottom: 16 }}>
        <StatCard label="Open incidents" value={data.totals.open_incidents} accent={data.totals.open_incidents > 0 ? "var(--danger)" : "var(--ok)"} />
        <StatCard label="Total incidents" value={data.totals.incidents} />
        <StatCard label="Log events (1h)" value={data.totals.log_events_last_hour} hint={`${data.totals.log_events} total`} />
        <StatCard label="Database" value={data.database_up ? "UP" : "DOWN"} accent={data.database_up ? "var(--ok)" : "var(--danger)"} />
      </div>

      <div className="grid cols-2" style={{ marginBottom: 16 }}>
        <div className="card">
          <h3>Incidents by severity</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={sevData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2a3d" />
              <XAxis dataKey="severity" stroke="#8b9bb4" fontSize={11} />
              <YAxis stroke="#8b9bb4" fontSize={11} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#101623", border: "1px solid #1f2a3d" }} />
              <Bar dataKey="count" fill="#4f8cff" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3>Incidents by authenticity</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={authData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2a3d" />
              <XAxis dataKey="authenticity" stroke="#8b9bb4" fontSize={10} />
              <YAxis stroke="#8b9bb4" fontSize={11} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#101623", border: "1px solid #1f2a3d" }} />
              <Bar dataKey="count" fill="#c084fc" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <h3>Recent incidents</h3>
        {data.recent_incidents.length === 0 ? (
          <div className="empty">No incidents yet — inject one from the Controlled Demo Lab.</div>
        ) : (
          <table>
            <thead>
              <tr><th>Time</th><th>Title</th><th>Severity</th><th>Status</th><th>Authenticity</th><th>Service</th></tr>
            </thead>
            <tbody>
              {data.recent_incidents.map((i) => (
                <tr key={i.id} className="clickable" onClick={() => navigate(`/investigation/${i.id}`)}>
                  <td className="mono">{fmtTime(i.created_at)}</td>
                  <td>{i.title}</td>
                  <td><SeverityBadge severity={i.severity} /></td>
                  <td>{i.status}</td>
                  <td><AuthenticityBadge value={i.authenticity} /></td>
                  <td className="mono">{i.source_service}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
