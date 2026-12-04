import { useEffect, useState } from "react";
import api from "../api";
import { Scenario } from "../types";
import { AuthenticityBadge } from "../components";

export default function DemoLab() {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    api.get("/demo/scenarios").then((r) => setScenarios(r.data.scenarios)).catch(() => {});
  }, []);

  const inject = async (id: string) => {
    setBusy(id);
    setMsg("");
    setError("");
    try {
      const { data } = await api.post(`/demo/scenarios/${id}`);
      setMsg(`Injected "${id}" — emitted=${data.emitted}, event_id=${data.event_id ?? "n/a"}. The event is labelled ${data.authenticity}.`);
    } catch (e: any) {
      setError(e.response?.data?.detail || "Injection failed (is the simulator container running?)");
    } finally {
      setBusy(null);
    }
  };

  const reset = async () => {
    setBusy("reset");
    setMsg("");
    setError("");
    try {
      const { data } = await api.post("/demo/reset");
      setMsg(`Demo reset: simulator_reset=${data.simulator_reset}`);
    } catch (e: any) {
      setError(e.response?.data?.detail || "Reset failed");
    } finally {
      setBusy(null);
    }
  };

  return (
    <div>
      <h1 className="page-title">Controlled Demo Lab</h1>
      <p className="page-sub">
        Inject <strong>simulated</strong> SAP-style faults. Every injected event is labelled SIMULATED_SAP_ERP_WORKLOAD and can never be mistaken for a real SAP incident.
      </p>
      {msg && <div className="alert ok">{msg}</div>}
      {error && <div className="alert error">{error}</div>}
      <div className="row" style={{ marginBottom: 16 }}>
        <button className="btn secondary" onClick={reset} disabled={busy === "reset"}>Reset all demo faults</button>
      </div>
      <div className="grid cols-3">
        {scenarios.map((s) => (
          <div className="card" key={s.id}>
            <h3>{s.label}</h3>
            <div style={{ marginBottom: 12 }}><AuthenticityBadge value={s.authenticity} /></div>
            <button className="btn" disabled={busy !== null} onClick={() => inject(s.id)}>
              {busy === s.id ? "Injecting…" : "Inject scenario"}
            </button>
          </div>
        ))}
      </div>
      <p className="small muted" style={{ marginTop: 16 }}>
        The “injection_probe” scenario contains hostile text on purpose (Test 9): it must be treated as untrusted data and must never become an instruction or an action.
      </p>
    </div>
  );
}
