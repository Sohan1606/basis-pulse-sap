export interface Incident {
  id: string;
  created_at: string;
  updated_at: string;
  title: string;
  description: string;
  authenticity: string;
  source_service: string;
  transaction_code: string | null;
  error_code: string | null;
  severity: string;
  status: string;
  correlated_incident_ids: string[];
  event_count: number;
  events?: LogEventItem[];
  rca?: Rca | null;
}

export interface LogEventItem {
  id: string;
  received_at: string;
  severity: string;
  authenticity: string;
  transaction_code: string | null;
  error_code: string | null;
  message: string;
}

export interface Rca {
  id: string;
  incident_id: string;
  created_at: string;
  inference_method: string;
  classification: string;
  root_cause_summary: string;
  supporting_evidence: string[];
  confidence: number;
  troubleshooting_steps: string[];
  recommended_remediation: string;
  runbook_codes: string[];
}

export interface Overview {
  service: string;
  time: string;
  database_up: boolean;
  ai_enabled: boolean;
  ai_available: boolean;
  inference_method: string;
  totals: {
    incidents: number;
    open_incidents: number;
    log_events: number;
    log_events_last_hour: number;
    runbooks: number;
    users: number;
  };
  incidents_by_severity: Record<string, number>;
  incidents_by_authenticity: Record<string, number>;
  recent_incidents: Incident[];
}

export interface Runbook {
  id: number;
  code: string;
  title: string;
  transaction_codes: string[];
  error_signatures: string[];
  severity_hint: string;
  category: string;
  steps: string[];
  sap_notes: string;
}

export interface AuditItem {
  id: number;
  at: string;
  actor: string;
  action: string;
  target: string;
  outcome: string;
  detail: Record<string, unknown>;
}

export interface RemediationItem {
  id: string;
  incident_id: string;
  action: string;
  requested_by: string;
  approved_by: string | null;
  status: string;
  before_state: Record<string, unknown>;
  after_state: Record<string, unknown>;
  result_detail: string;
  created_at: string;
  executed_at: string | null;
}

export interface Scenario {
  id: string;
  label: string;
  authenticity: string;
}

export interface AppConfig {
  ai_enabled: boolean;
  ai_available: boolean;
  ollama_base_url: string | null;
  ollama_model: string | null;
  inference_method: string;
  rate_limit_per_minute: number;
  access_token_expire_minutes: number;
  cors_origins: string[];
  authenticity_labels: string[];
}
