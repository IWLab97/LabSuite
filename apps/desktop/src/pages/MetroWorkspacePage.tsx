import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  api,
  AuditEvent,
  CalibrationRecord,
  Confirmation,
  Equipment,
  MaintenanceEvent,
  OutOfServiceEvent,
  Traceability,
  newId,
} from "../api";

const TABS = [
  "Identity",
  "Calibration",
  "Confirmation",
  "Traceability",
  "Maintenance",
  "Intervals",
  "Monitoring",
  "Audit",
] as const;

type Tab = (typeof TABS)[number];

const KINDS = ["INSTRUMENT", "SOFTWARE", "STANDARD", "CRM", "AUXILIARY", "EMBEDDED"];
const STATUSES = [
  "IN_SERVICE",
  "OUT_OF_SERVICE",
  "UNDER_CALIBRATION",
  "UNDER_MAINTENANCE",
  "ABEYANCE",
  "RETIRED",
];

export default function MetroWorkspacePage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [tab, setTab] = useState<Tab>("Identity");
  const [equipment, setEquipment] = useState<Equipment | null>(null);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function load() {
    setError("");
    try {
      const eq = await api.getEquipment(id);
      setEquipment(eq);
      setAudit(await api.listAudit(id));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  useEffect(() => {
    void load();
  }, [id]);

  async function save() {
    if (!equipment) return;
    setSaving(true);
    setError("");
    try {
      const saved = await api.saveEquipment(equipment.id, equipment);
      setEquipment(saved);
      setAudit(await api.listAudit(saved.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (!equipment) return;
    if (!window.confirm(`Delete “${equipment.name}”?`)) return;
    await api.deleteEquipment(equipment.id);
    navigate("/metro");
  }

  const title = useMemo(() => equipment?.name ?? "Equipment", [equipment]);

  if (!equipment && !error) {
    return <p className="muted">Loading…</p>;
  }
  if (!equipment) {
    return (
      <div>
        <p className="error">{error}</p>
        <Link to="/metro">Back to list</Link>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <p className="muted" style={{ margin: 0 }}>
            <Link to="/metro">PyMetro</Link> / {equipment.unique_id || equipment.id.slice(0, 8)}
          </p>
          <h1>{title}</h1>
          <p>
            Status {equipment.status} · monitor{" "}
            <span
              className={`badge ${
                equipment.monitor_status === "OVERDUE"
                  ? "badge-overdue"
                  : equipment.monitor_status === "DUE"
                    ? "badge-due"
                    : "badge-ok"
              }`}
            >
              {equipment.monitor_status}
            </span>
          </p>
        </div>
        <div className="toolbar">
          <a className="btn" href={api.pdfUrl(equipment.id)} target="_blank" rel="noreferrer">
            Export PDF
          </a>
          <button className="btn btn-primary" type="button" disabled={saving} onClick={() => void save()}>
            {saving ? "Saving…" : "Save"}
          </button>
          <button className="btn btn-danger" type="button" onClick={() => void remove()}>
            Delete
          </button>
        </div>
      </div>

      {error && <p className="error">{error}</p>}

      <div className="tabs">
        {TABS.map((name) => (
          <button
            key={name}
            type="button"
            className={`tab ${tab === name ? "active" : ""}`}
            onClick={() => setTab(name)}
          >
            {name}
          </button>
        ))}
      </div>

      <div className="panel">
        {tab === "Identity" && (
          <IdentityTab equipment={equipment} onChange={setEquipment} />
        )}
        {tab === "Calibration" && (
          <CalibrationTab equipment={equipment} onChange={setEquipment} />
        )}
        {tab === "Confirmation" && (
          <ConfirmationTab equipment={equipment} onChange={setEquipment} />
        )}
        {tab === "Traceability" && (
          <TraceabilityTab equipment={equipment} onChange={setEquipment} />
        )}
        {tab === "Maintenance" && (
          <MaintenanceTab equipment={equipment} onChange={setEquipment} />
        )}
        {tab === "Intervals" && (
          <IntervalsTab equipment={equipment} onChange={setEquipment} />
        )}
        {tab === "Monitoring" && <MonitoringTab equipment={equipment} />}
        {tab === "Audit" && <AuditTab events={audit} />}
      </div>
    </div>
  );
}

function IdentityTab({
  equipment,
  onChange,
}: {
  equipment: Equipment;
  onChange: (eq: Equipment) => void;
}) {
  const set = <K extends keyof Equipment>(key: K, value: Equipment[K]) =>
    onChange({ ...equipment, [key]: value });

  return (
    <div className="form-grid">
      <label>
        Name
        <input value={equipment.name} onChange={(e) => set("name", e.target.value)} />
      </label>
      <label>
        Unique ID
        <input value={equipment.unique_id} onChange={(e) => set("unique_id", e.target.value)} />
      </label>
      <label>
        Kind
        <select value={equipment.kind} onChange={(e) => set("kind", e.target.value)}>
          {KINDS.map((k) => (
            <option key={k} value={k}>
              {k}
            </option>
          ))}
        </select>
      </label>
      <label>
        Status
        <select value={equipment.status} onChange={(e) => set("status", e.target.value)}>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </label>
      <label>
        Manufacturer
        <input
          value={equipment.manufacturer}
          onChange={(e) => set("manufacturer", e.target.value)}
        />
      </label>
      <label>
        Model
        <input value={equipment.model} onChange={(e) => set("model", e.target.value)} />
      </label>
      <label>
        Serial
        <input
          value={equipment.serial_number}
          onChange={(e) => set("serial_number", e.target.value)}
        />
      </label>
      <label>
        Location
        <input value={equipment.location} onChange={(e) => set("location", e.target.value)} />
      </label>
      <label style={{ gridColumn: "1 / -1" }}>
        Intended use
        <textarea
          value={equipment.intended_use}
          onChange={(e) => set("intended_use", e.target.value)}
        />
      </label>
      <label>
        Manual ref
        <input
          value={equipment.operating_manual_ref}
          onChange={(e) => set("operating_manual_ref", e.target.value)}
        />
      </label>
      <label>
        Seal ID
        <input value={equipment.seal_id} onChange={(e) => set("seal_id", e.target.value)} />
      </label>
      <label>
        Seal present
        <select
          value={equipment.seal_present ? "yes" : "no"}
          onChange={(e) => set("seal_present", e.target.value === "yes")}
        >
          <option value="no">No</option>
          <option value="yes">Yes</option>
        </select>
      </label>
    </div>
  );
}

function CalibrationTab({
  equipment,
  onChange,
}: {
  equipment: Equipment;
  onChange: (eq: Equipment) => void;
}) {
  function update(index: number, patch: Partial<CalibrationRecord>) {
    const calibrations = equipment.calibrations.map((c, i) =>
      i === index ? { ...c, ...patch } : c,
    );
    onChange({ ...equipment, calibrations });
  }

  function add() {
    onChange({
      ...equipment,
      calibrations: [
        ...equipment.calibrations,
        {
          id: newId(),
          certificate_ref: "",
          performed_on: null,
          due_date: null,
          provider: "",
          accreditation_number: "",
          certificate_path: "",
          notes: "",
          points: [],
        },
      ],
    });
  }

  function remove(index: number) {
    onChange({
      ...equipment,
      calibrations: equipment.calibrations.filter((_, i) => i !== index),
    });
  }

  return (
    <div className="stack">
      <div className="toolbar">
        <button className="btn" type="button" onClick={add}>
          Add calibration
        </button>
      </div>
      {equipment.calibrations.map((cal, index) => (
        <div key={cal.id} className="stack" style={{ borderTop: "1px solid var(--border)", paddingTop: "0.75rem" }}>
          <div className="form-grid">
            <label>
              Certificate
              <input
                value={cal.certificate_ref}
                onChange={(e) => update(index, { certificate_ref: e.target.value })}
              />
            </label>
            <label>
              Performed on
              <input
                type="date"
                value={cal.performed_on ?? ""}
                onChange={(e) => update(index, { performed_on: e.target.value || null })}
              />
            </label>
            <label>
              Due date
              <input
                type="date"
                value={cal.due_date ?? ""}
                onChange={(e) => update(index, { due_date: e.target.value || null })}
              />
            </label>
            <label>
              Provider
              <input
                value={cal.provider}
                onChange={(e) => update(index, { provider: e.target.value })}
              />
            </label>
            <label>
              Accreditation #
              <input
                value={cal.accreditation_number}
                onChange={(e) => update(index, { accreditation_number: e.target.value })}
              />
            </label>
            <label>
              Certificate path
              <input
                value={cal.certificate_path}
                onChange={(e) => update(index, { certificate_path: e.target.value })}
              />
            </label>
            <label style={{ gridColumn: "1 / -1" }}>
              Notes
              <textarea
                value={cal.notes}
                onChange={(e) => update(index, { notes: e.target.value })}
              />
            </label>
          </div>
          <button className="btn btn-danger" type="button" onClick={() => remove(index)}>
            Remove
          </button>
        </div>
      ))}
      {equipment.calibrations.length === 0 && <p className="muted">No calibration records.</p>}
    </div>
  );
}

function ConfirmationTab({
  equipment,
  onChange,
}: {
  equipment: Equipment;
  onChange: (eq: Equipment) => void;
}) {
  async function evaluate(index: number) {
    const conf = equipment.confirmations[index];
    const { result } = await api.evaluateConfirmation(conf);
    const confirmations = equipment.confirmations.map((c, i) =>
      i === index ? { ...c, result } : c,
    );
    onChange({ ...equipment, confirmations });
  }

  function update(index: number, patch: Partial<Confirmation>) {
    const confirmations = equipment.confirmations.map((c, i) =>
      i === index ? { ...c, ...patch } : c,
    );
    onChange({ ...equipment, confirmations });
  }

  function add() {
    onChange({
      ...equipment,
      confirmations: [
        ...equipment.confirmations,
        {
          id: newId(),
          method_ref: "",
          intended_use: equipment.intended_use,
          mpe_limit: "",
          measured_error: "",
          uncertainty: "",
          decision_rule: "|E|+U<=MPE",
          result: "CONFORMING",
          authorised_by: "",
          authorised_on: null,
          limitations_notes: "",
          notes: "",
        },
      ],
    });
  }

  return (
    <div className="stack">
      <div className="toolbar">
        <button className="btn" type="button" onClick={add}>
          Add confirmation
        </button>
      </div>
      {equipment.confirmations.map((conf, index) => (
        <div key={conf.id} className="stack" style={{ borderTop: "1px solid var(--border)", paddingTop: "0.75rem" }}>
          <div className="form-grid">
            <label>
              Method ref
              <input
                value={conf.method_ref}
                onChange={(e) => update(index, { method_ref: e.target.value })}
              />
            </label>
            <label>
              Result
              <input value={conf.result} readOnly />
            </label>
            <label>
              MPE
              <input
                value={conf.mpe_limit}
                onChange={(e) => update(index, { mpe_limit: e.target.value })}
              />
            </label>
            <label>
              Error
              <input
                value={conf.measured_error}
                onChange={(e) => update(index, { measured_error: e.target.value })}
              />
            </label>
            <label>
              Uncertainty
              <input
                value={conf.uncertainty}
                onChange={(e) => update(index, { uncertainty: e.target.value })}
              />
            </label>
            <label>
              Decision rule
              <input
                value={conf.decision_rule}
                onChange={(e) => update(index, { decision_rule: e.target.value })}
              />
            </label>
            <label style={{ gridColumn: "1 / -1" }}>
              Intended use
              <textarea
                value={conf.intended_use}
                onChange={(e) => update(index, { intended_use: e.target.value })}
              />
            </label>
            <label>
              Authorised by
              <input
                value={conf.authorised_by}
                onChange={(e) => update(index, { authorised_by: e.target.value })}
              />
            </label>
            <label>
              Authorised on
              <input
                type="date"
                value={conf.authorised_on ?? ""}
                onChange={(e) => update(index, { authorised_on: e.target.value || null })}
              />
            </label>
          </div>
          <button className="btn" type="button" onClick={() => void evaluate(index)}>
            Evaluate |E|+U ≤ MPE
          </button>
        </div>
      ))}
      {equipment.confirmations.length === 0 && <p className="muted">No confirmations.</p>}
    </div>
  );
}

function TraceabilityTab({
  equipment,
  onChange,
}: {
  equipment: Equipment;
  onChange: (eq: Equipment) => void;
}) {
  function update(index: number, patch: Partial<Traceability>) {
    const traceability = equipment.traceability.map((t, i) =>
      i === index ? { ...t, ...patch } : t,
    );
    onChange({ ...equipment, traceability });
  }

  function add() {
    onChange({
      ...equipment,
      traceability: [
        ...equipment.traceability,
        {
          id: newId(),
          reference_standard: "",
          higher_body: "",
          chain_summary: "",
          notes: "",
        },
      ],
    });
  }

  return (
    <div className="stack">
      <button className="btn" type="button" onClick={add}>
        Add traceability
      </button>
      {equipment.traceability.map((row, index) => (
        <div key={row.id} className="form-grid">
          <label>
            Reference standard
            <input
              value={row.reference_standard}
              onChange={(e) => update(index, { reference_standard: e.target.value })}
            />
          </label>
          <label>
            Higher body
            <input
              value={row.higher_body}
              onChange={(e) => update(index, { higher_body: e.target.value })}
            />
          </label>
          <label style={{ gridColumn: "1 / -1" }}>
            Chain summary
            <textarea
              value={row.chain_summary}
              onChange={(e) => update(index, { chain_summary: e.target.value })}
            />
          </label>
        </div>
      ))}
    </div>
  );
}

function MaintenanceTab({
  equipment,
  onChange,
}: {
  equipment: Equipment;
  onChange: (eq: Equipment) => void;
}) {
  function updateMaint(index: number, patch: Partial<MaintenanceEvent>) {
    const maintenance_events = equipment.maintenance_events.map((m, i) =>
      i === index ? { ...m, ...patch } : m,
    );
    onChange({ ...equipment, maintenance_events });
  }

  function updateOos(index: number, patch: Partial<OutOfServiceEvent>) {
    const oos_events = equipment.oos_events.map((o, i) =>
      i === index ? { ...o, ...patch } : o,
    );
    onChange({ ...equipment, oos_events });
  }

  return (
    <div className="stack">
      <div className="toolbar">
        <button
          className="btn"
          type="button"
          onClick={() =>
            onChange({
              ...equipment,
              maintenance_events: [
                ...equipment.maintenance_events,
                {
                  id: newId(),
                  kind: "PREVENTIVE",
                  event_date: null,
                  description: "",
                  performed_by: "",
                  outcome: "",
                  post_check_required: false,
                  notes: "",
                },
              ],
            })
          }
        >
          Add maintenance
        </button>
        <button
          className="btn"
          type="button"
          onClick={() =>
            onChange({
              ...equipment,
              oos_events: [
                ...equipment.oos_events,
                {
                  id: newId(),
                  reason: "",
                  isolated_on: null,
                  label_applied: false,
                  software_blocked: false,
                  impact_assessment: "",
                  returned_on: null,
                  impact_items: [],
                },
              ],
            })
          }
        >
          Add OOS event
        </button>
      </div>
      <h3 style={{ margin: 0 }}>Maintenance</h3>
      {equipment.maintenance_events.map((m, index) => (
        <div key={m.id} className="form-grid">
          <label>
            Kind
            <select value={m.kind} onChange={(e) => updateMaint(index, { kind: e.target.value })}>
              <option value="PREVENTIVE">PREVENTIVE</option>
              <option value="CORRECTIVE">CORRECTIVE</option>
            </select>
          </label>
          <label>
            Date
            <input
              type="date"
              value={m.event_date ?? ""}
              onChange={(e) => updateMaint(index, { event_date: e.target.value || null })}
            />
          </label>
          <label style={{ gridColumn: "1 / -1" }}>
            Description
            <textarea
              value={m.description}
              onChange={(e) => updateMaint(index, { description: e.target.value })}
            />
          </label>
        </div>
      ))}
      <h3 style={{ margin: 0 }}>Out of service</h3>
      {equipment.oos_events.map((o, index) => (
        <div key={o.id} className="form-grid">
          <label style={{ gridColumn: "1 / -1" }}>
            Reason
            <input value={o.reason} onChange={(e) => updateOos(index, { reason: e.target.value })} />
          </label>
          <label>
            Isolated on
            <input
              type="date"
              value={o.isolated_on ?? ""}
              onChange={(e) => updateOos(index, { isolated_on: e.target.value || null })}
            />
          </label>
          <label style={{ gridColumn: "1 / -1" }}>
            Impact assessment
            <textarea
              value={o.impact_assessment}
              onChange={(e) => updateOos(index, { impact_assessment: e.target.value })}
            />
          </label>
        </div>
      ))}
    </div>
  );
}

function IntervalsTab({
  equipment,
  onChange,
}: {
  equipment: Equipment;
  onChange: (eq: Equipment) => void;
}) {
  return (
    <div className="form-grid">
      <label>
        Interval (months)
        <input
          type="number"
          value={equipment.calibration_interval_months ?? ""}
          onChange={(e) =>
            onChange({
              ...equipment,
              calibration_interval_months: e.target.value ? Number(e.target.value) : null,
            })
          }
        />
      </label>
      <label>
        Proposed interval
        <input
          type="number"
          value={equipment.proposed_interval_months ?? ""}
          onChange={(e) =>
            onChange({
              ...equipment,
              proposed_interval_months: e.target.value ? Number(e.target.value) : null,
            })
          }
        />
      </label>
      <label>
        Method
        <input
          value={equipment.interval_method}
          onChange={(e) => onChange({ ...equipment, interval_method: e.target.value })}
        />
      </label>
      <label style={{ gridColumn: "1 / -1" }}>
        Drift notes
        <textarea
          value={equipment.drift_notes}
          onChange={(e) => onChange({ ...equipment, drift_notes: e.target.value })}
        />
      </label>
      <label>
        Calibration due
        <input
          type="date"
          value={equipment.calibration_due ?? ""}
          onChange={(e) =>
            onChange({ ...equipment, calibration_due: e.target.value || null })
          }
        />
      </label>
      <label>
        Next maintenance
        <input
          type="date"
          value={equipment.next_maintenance_due ?? ""}
          onChange={(e) =>
            onChange({ ...equipment, next_maintenance_due: e.target.value || null })
          }
        />
      </label>
    </div>
  );
}

function MonitoringTab({ equipment }: { equipment: Equipment }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Source</th>
            <th>Description</th>
            <th>Due</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {equipment.monitoring.map((item, index) => (
            <tr key={`${item.source}-${index}`}>
              <td>{item.source}</td>
              <td>{item.description}</td>
              <td>{item.due_date ?? "—"}</td>
              <td>
                <span
                  className={`badge ${
                    item.status === "OVERDUE"
                      ? "badge-overdue"
                      : item.status === "DUE"
                        ? "badge-due"
                        : "badge-ok"
                  }`}
                >
                  {item.status}
                </span>
              </td>
            </tr>
          ))}
          {equipment.monitoring.length === 0 && (
            <tr>
              <td colSpan={4} className="muted">
                No monitoring items.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

function AuditTab({ events }: { events: AuditEvent[] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>When</th>
            <th>User</th>
            <th>Action</th>
            <th>Detail</th>
          </tr>
        </thead>
        <tbody>
          {events.map((event) => (
            <tr key={event.id}>
              <td>{new Date(event.timestamp).toLocaleString()}</td>
              <td>{event.username || "—"}</td>
              <td>{event.action_type}</td>
              <td style={{ whiteSpace: "normal" }}>{event.detail}</td>
            </tr>
          ))}
          {events.length === 0 && (
            <tr>
              <td colSpan={4} className="muted">
                No audit events.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
