const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8787";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export type ModuleInfo = {
  id: string;
  name: string;
  status: string;
  summary: string;
};

export type EquipmentSummary = {
  id: string;
  name: string;
  unique_id: string;
  kind: string;
  status: string;
  location: string;
  calibration_due: string | null;
  next_maintenance_due: string | null;
  monitor_status: string;
};

export type CalibrationPoint = {
  id: string;
  nominal: string;
  error: string;
  expanded_uncertainty: string;
  coverage_factor: number;
};

export type CalibrationRecord = {
  id: string;
  certificate_ref: string;
  performed_on: string | null;
  due_date: string | null;
  provider: string;
  accreditation_number: string;
  certificate_path: string;
  notes: string;
  points: CalibrationPoint[];
};

export type Confirmation = {
  id: string;
  method_ref: string;
  intended_use: string;
  mpe_limit: string;
  measured_error: string;
  uncertainty: string;
  decision_rule: string;
  result: string;
  authorised_by: string;
  authorised_on: string | null;
  limitations_notes: string;
  notes: string;
};

export type Traceability = {
  id: string;
  reference_standard: string;
  higher_body: string;
  chain_summary: string;
  notes: string;
};

export type MaintenanceEvent = {
  id: string;
  kind: string;
  event_date: string | null;
  description: string;
  performed_by: string;
  outcome: string;
  post_check_required: boolean;
  notes: string;
};

export type OosImpactItem = {
  id: string;
  method_id: string;
  method_code: string;
  method_name: string;
  instrument_id: string;
  match_key: string;
  review_status: string;
  notes: string;
};

export type OutOfServiceEvent = {
  id: string;
  reason: string;
  isolated_on: string | null;
  label_applied: boolean;
  software_blocked: boolean;
  impact_assessment: string;
  returned_on: string | null;
  impact_items: OosImpactItem[];
};

export type MonitoringItem = {
  source: string;
  description: string;
  due_date: string | null;
  status: string;
};

export type Equipment = {
  id: string;
  name: string;
  unique_id: string;
  kind: string;
  status: string;
  manufacturer: string;
  model: string;
  serial_number: string;
  location: string;
  intended_use: string;
  operating_manual_ref: string;
  seal_present: boolean;
  seal_id: string;
  calibration_due: string | null;
  next_maintenance_due: string | null;
  calibration_interval_months: number | null;
  interval_method: string;
  proposed_interval_months: number | null;
  drift_notes: string;
  created_at: string | null;
  updated_at: string | null;
  calibrations: CalibrationRecord[];
  confirmations: Confirmation[];
  traceability: Traceability[];
  maintenance_events: MaintenanceEvent[];
  oos_events: OutOfServiceEvent[];
  monitor_status: string;
  monitoring: MonitoringItem[];
};

export type AuditEvent = {
  id: string;
  equipment_id: string;
  username: string;
  action_type: string;
  detail: string;
  timestamp: string;
};

export const api = {
  health: () => request<{ status: string }>("/api/health"),
  modules: () => request<ModuleInfo[]>("/api/modules"),
  listEquipment: () => request<EquipmentSummary[]>("/api/metro/equipment"),
  getEquipment: (id: string) => request<Equipment>(`/api/metro/equipment/${id}`),
  createEquipment: (body: { name: string; kind?: string; unique_id?: string }) =>
    request<Equipment>("/api/metro/equipment", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  saveEquipment: (id: string, body: Equipment) =>
    request<Equipment>(`/api/metro/equipment/${id}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  deleteEquipment: (id: string) =>
    request<void>(`/api/metro/equipment/${id}`, { method: "DELETE" }),
  listAudit: (id: string) =>
    request<AuditEvent[]>(`/api/metro/equipment/${id}/audit`),
  evaluateConfirmation: (body: Partial<Confirmation>) =>
    request<{ result: string }>("/api/metro/confirmations/evaluate", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  pdfUrl: (id: string) => `${API_BASE}/api/metro/equipment/${id}/pdf`,
};

export function newId(): string {
  return crypto.randomUUID();
}
