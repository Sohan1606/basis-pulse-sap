import { useEffect, useState } from "react";
import api from "../api";
import { AppConfig } from "../types";
import { Spinner } from "../components";

export default function Config() {
  const [cfg, setCfg] = useState<AppConfig | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get<AppConfig>("/config")
      .then((r) => setCfg(r.data))
      .catch((e) => setError(e.response?.data?.detail || "Failed to load config"));
  }, []);

  if (error) return <div className="alert error">{error}</div>;
  if (!cfg) return <Spinner />;

  return (
    <div>
      <h1 className="page-title">System Configuration</h1>
      <p className="page-sub">Non-secret runtime configuration. Secrets live only in your local <span className="mono">.env</span> (never committed).</p>
      <div className="grid cols-2">
        <div className="card">
          <h3>Intelligence layer</h3>
          <dl className="kv">
            <dt>AI enabled</dt><dd>{String(cfg.ai_enabled)}</dd>
            <dt>Ollama reachable</dt><dd>{String(cfg.ai_available)}</dd>
            <dt>Active inference method</dt><dd>{cfg.inference_method}</dd>
            <dt>Ollama URL</dt><dd>{cfg.ollama_base_url || "— (disabled)"}</dd>
            <dt>Ollama model</dt><dd>{cfg.ollama_model || "— (disabled)"}</dd>
          </dl>
          <p className="small muted" style={{ marginTop: 10 }}>
            To enable local AI: install Ollama on Windows, run <span className="mono">ollama pull qwen2.5:3b</span>, then set
            AI_ENABLED=true in .env and restart. The model is never downloaded automatically and the platform works without it.
          </p>
        </div>
        <div className="card">
          <h3>Security posture</h3>
          <dl className="kv">
            <dt>Rate limit</dt><dd>{cfg.rate_limit_per_minute}/min per client</dd>
            <dt>JWT lifetime</dt><dd>{cfg.access_token_expire_minutes} min (HS256)</dd>
            <dt>CORS origins</dt><dd>{cfg.cors_origins.join(", ")}</dd>
            <dt>Authenticity labels</dt><dd>{cfg.authenticity_labels.join(", ")}</dd>
          </dl>
        </div>
      </div>
    </div>
  );
}
