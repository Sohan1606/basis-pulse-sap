import { useEffect, useState } from "react";
import api from "../api";
import { AuditItem, Incident, RemediationItem } from "../types";
import { Spinner, StatusBadge, fmtTime } from "../components";

const ACTIONS = ["RESET_SIMULATOR", "RESTART_SIMULATOR", "VERIFY_DB", "RECHECK_HEALTH", "CLOSE_INCIDENT"];

export default function Remediation() {
  const [audit, setAudit] = useState<AuditItem[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [rems, setRems] = useState<RemediationItem[]>([]);
  const [selected, setSelected] = useState("");
  const [action, setAction] = useState(ACTIONS[0]);
  const [approve, setApprove] = useState(false);
  const [note, setNote] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    const [a, i] = await Promise.all([
      api.get<AuditItem[]>("/audit", { params: { limit: 100 } }),
      api.get("/incidents", { params: { limit: 30 } }),
    ]);
    setAudit(a.data);
    setIncidents(i.data.items);
    if (selected) {
      const r = await api.get<RemediationItem[]>(`/incidents/${selected}/remediations`);
      setRems(r.data);
    }
  };

  useEffect(() => {
    load().catch((e) => setError(e.response?.data?.detail || "Failed to load"));
    const t = setInterval(() => load().catch(() => {}), 10000);
    return () => clearInterval(t);
  }, [selected]);

  const execute = async () => {
    setMsg("");
    setError("");
    try {
      const { data } = await api.post(`/incidents/${selected}/remediate`, { action, approve, note });
      setMsg(`Action ${action} → ${data.remediation.status}. Incident now ${data.incident_status}.`);
      setApprove(false);
      await load();
    } catch (e: any) {
      setError(e.response?.data?.detail || "Remediation failed");
    }
  };

  return (
    <div>
      <h1 className="page-title">Remediation & Audit Trail</h1>
      <p className="page-sub">
        Guarded remediation: allow-listed actions only, RBAC enforced, explicit approval required, before/after state recorded.
      </p>

      {msg && <div className="alert ok">{msg}</div>}
      {error && <div className="alert error">{error}</div>}

      <div className="grid cols-2" style={{ marginBottom: 16 }}>
        <div className="card">
          <h3>Execute guarded remediation</h3>
          <label>Incident</label>
          <select value={selected} onChange={(e) => setSelected(e.target.value)}>
            <option value="">Select an incident…</option>
            {incidents.map((i) => <option key={i.id} value={i.id}>{i.title}</option>)}
          </select>
          <label>Action (allow-list only)</label>
          <select value={action} onChange={(e) => setAction(e.target.value)}>
            {ACTIONS.map((a) => <option key={a}>{a}</option>)}
          </select>
          <label>Note</label>
          <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Reason / change ticket" />
          <label style={{ display: "flex", alignItems: "center", gap: 8, color: "var(--text)" }}>
            <input type="checkbox" checked={approve} onChange={(e) => setApprove(e.target.checked)} style={{ width: "auto" }} />
            I explicitly approve this action
          </label>
          <div style={{ marginTop: 12 }}>
            <button className="btn danger" disabled={!selected} onClick={execute}>Execute with approval</button>
          </div>
          {!approve && <p className="small muted" style={{ marginTop: 8 }}>Without the approval checkbox the API returns HTTP 403.</p>}
        </div>

        <div className="card">
          <h3>Remediations for selected incident</h3>
          {!selected ? <div className="empty">Select an incident.</div> : rems.length === 0 ? <div className="empty">None yet.</div> : (
            <table>
              <thead><tr><th>Time</th><th>Action</th><th>Status</th><th>By</th></tr></thead>
              <tbody>
                {rems.map((r) => (
                  <tr key={r.id}>
                    <td className="mono">{fmtTime(r.created_at)}</td>
                    <td className="mono">{r.action}</td>
                    <td><StatusBadge status={r.status} /></td>
                    <td className="mono">{r.approved_by || r.requested_by}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <div className="card">
        <h3>Audit trail (last 100 events — ADMIN)</h3>
        {!audit.length ? <Spinner /> : (
          <div style={{ maxHeight: 420, overflowY: "auto" }}>
            <table>
              <thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Target</th><th>Outcome</th></tr></thead>
              <tbody>
                {audit.map((a) => (
                  <tr key={a.id}>
                    <td className="mono">{fmtTime(a.at)}</td>
                    <td className="mono">{a.actor}</td>
                    <td className="mono">{a.action}</td>
                    <td className="mono">{a.target?.slice(0, 40)}</td>
                    <td><span className={`badge ${a.outcome === "SUCCESS" ? "success" : "denied"}`}>{a.outcome}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
