import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../api";
import { Incident, Rca, Runbook } from "../types";
import { AuthenticityBadge, SeverityBadge, Spinner, StatusBadge, fmtTime } from "../components";

export default function Investigation() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [incident, setIncident] = useState<Incident | null>(null);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [runbooks, setRunbooks] = useState<Runbook[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const loadList = async () => {
    const { data } = await api.get("/incidents", { params: { limit: 50 } });
    setIncidents(data.items);
  };

  const loadDetail = async (iid: string) => {
    const { data } = await api.get<Incident>(`/incidents/${iid}`);
    setIncident(data);
    if (data.rca) {
      const rb = await api.get<Runbook[]>("/runbooks");
      setRunbooks(rb.data.filter((r) => data.rca!.runbook_codes.includes(r.code)));
    }
  };

  useEffect(() => {
    loadList().catch(() => {});
    if (id) {
      loadDetail(id).catch((e) => setError(e.response?.data?.detail || "Failed to load incident"));
    }
  }, [id]);

  const analyze = async () => {
    if (!id) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post(`/incidents/${id}/analyze`);
      await loadDetail(id);
      setMsg("RCA report generated.");
    } catch (e: any) {
      setError(e.response?.data?.detail || "Analysis failed");
    } finally {
      setBusy(false);
    }
  };

  if (!id) {
    return (
      <div>
        <h1 className="page-title">Incident Investigation & RCA</h1>
        <p className="page-sub">Select an incident to investigate. Every report states its inference method.</p>
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <table>
            <thead><tr><th>Created</th><th>Title</th><th>Severity</th><th>Status</th><th>Authenticity</th><th></th></tr></thead>
            <tbody>
              {incidents.map((i) => (
                <tr key={i.id} className="clickable" onClick={() => navigate(`/investigation/${i.id}`)}>
                  <td className="mono">{fmtTime(i.created_at)}</td>
                  <td>{i.title}</td>
                  <td><SeverityBadge severity={i.severity} /></td>
                  <td><StatusBadge status={i.status} /></td>
                  <td><AuthenticityBadge value={i.authenticity} /></td>
                  <td>Investigate →</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  if (error && !incident) return <div className="alert error">{error}</div>;
  if (!incident) return <Spinner />;

  const rca: Rca | null = incident.rca ?? null;

  return (
    <div>
      <div className="detail-head">
        <h1 className="page-title" style={{ margin: 0 }}>{incident.title}</h1>
        <SeverityBadge severity={incident.severity} />
        <StatusBadge status={incident.status} />
        <AuthenticityBadge value={incident.authenticity} />
      </div>
      <p className="page-sub">
        Created {fmtTime(incident.created_at)} · Service <span className="mono">{incident.source_service}</span>
        {incident.transaction_code && <> · Txn <span className="mono">{incident.transaction_code}</span></>}
        {incident.correlated_incident_ids.length > 0 && <> · Correlated with {incident.correlated_incident_ids.length} incident(s)</>}
      </p>

      {msg && <div className="alert ok">{msg}</div>}
      {error && <div className="alert error">{error}</div>}

      <div className="row" style={{ marginBottom: 16 }}>
        <button className="btn" onClick={analyze} disabled={busy}>{busy ? "Analyzing…" : "Run RCA analysis"}</button>
      </div>

      <div className="section-gap">
        <div className="card">
          <h3>RCA report</h3>
          {!rca ? (
            <div className="empty">No RCA yet — press “Run RCA analysis”. Works with or without an AI model.</div>
          ) : (
            <div>
              <p className="small">
                Inference method: <span className={`badge ${rca.inference_method === "OLLAMA_LOCAL" ? "info" : "warning"}`}>{rca.inference_method}</span>{" "}
                · Confidence: <strong>{(rca.confidence * 100).toFixed(0)}%</strong> · {fmtTime(rca.created_at)}
              </p>
              <dl className="kv">
                <dt>Classification</dt><dd>{rca.classification}</dd>
                <dt>Root cause</dt><dd>{rca.root_cause_summary}</dd>
                <dt>Recommended remediation</dt><dd>{rca.recommended_remediation}</dd>
                <dt>Runbooks</dt><dd>{rca.runbook_codes.join(", ") || "—"}</dd>
              </dl>
              <h3 style={{ marginTop: 14 }}>Supporting evidence</h3>
              <ul>{rca.supporting_evidence.map((e, i) => <li key={i} className="mono small">{e}</li>)}</ul>
              <h3 style={{ marginTop: 14 }}>Troubleshooting steps</h3>
              <ol className="steps">{rca.troubleshooting_steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
            </div>
          )}
        </div>

        {runbooks.length > 0 && (
          <div className="card">
            <h3>Matched runbooks</h3>
            {runbooks.map((rb) => (
              <div key={rb.code} style={{ marginBottom: 14 }}>
                <strong className="mono">{rb.code}</strong> — {rb.title}
                <ol className="steps" style={{ marginTop: 6 }}>{rb.steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
                <p className="small muted">{rb.sap_notes}</p>
              </div>
            ))}
          </div>
        )}

        <div className="card">
          <h3>Events ({incident.events?.length ?? 0})</h3>
          {incident.events?.map((e) => (
            <div className="log-line" key={e.id}>
              <span className="ts">{fmtTime(e.received_at)}</span>
              <SeverityBadge severity={e.severity} />{" "}
              <span className="mono">{e.error_code || "—"}</span> {e.message}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
