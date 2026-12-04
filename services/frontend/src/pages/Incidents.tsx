import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";
import { Incident } from "../types";
import { AuthenticityBadge, SeverityBadge, Spinner, StatusBadge, fmtTime } from "../components";

export default function Incidents() {
  const [items, setItems] = useState<Incident[]>([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const load = async () => {
      try {
        const params: Record<string, string> = {};
        if (status) params.status = status;
        const { data } = await api.get("/incidents", { params });
        setItems(data.items);
        setTotal(data.total);
      } catch (e: any) {
        setError(e.response?.data?.detail || "Failed to load incidents");
      }
    };
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, [status]);

  if (error) return <div className="alert error">{error}</div>;

  return (
    <div>
      <h1 className="page-title">Incident Management</h1>
      <p className="page-sub">{total} incident(s) · filter by status</p>
      <div className="row" style={{ marginBottom: 14 }}>
        <select value={status} onChange={(e) => setStatus(e.target.value)} style={{ width: 220 }}>
          <option value="">All statuses</option>
          {["OPEN", "ANALYZED", "REMEDIATING", "RESOLVED", "CLOSED"].map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
      {!items.length ? <Spinner /> : (
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <table>
            <thead>
              <tr><th>Created</th><th>Title</th><th>Error code</th><th>Txn</th><th>Severity</th><th>Status</th><th>Authenticity</th><th>Events</th></tr>
            </thead>
            <tbody>
              {items.map((i) => (
                <tr key={i.id} className="clickable" onClick={() => navigate(`/investigation/${i.id}`)}>
                  <td className="mono">{fmtTime(i.created_at)}</td>
                  <td>{i.title}</td>
                  <td className="mono">{i.error_code || "—"}</td>
                  <td className="mono">{i.transaction_code || "—"}</td>
                  <td><SeverityBadge severity={i.severity} /></td>
                  <td><StatusBadge status={i.status} /></td>
                  <td><AuthenticityBadge value={i.authenticity} /></td>
                  <td className="mono">{i.event_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
