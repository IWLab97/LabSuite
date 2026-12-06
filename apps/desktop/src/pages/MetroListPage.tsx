import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, EquipmentSummary } from "../api";

function statusBadge(status: string) {
  if (status === "OVERDUE") return "badge-overdue";
  if (status === "DUE") return "badge-due";
  return "badge-ok";
}

export default function MetroListPage() {
  const navigate = useNavigate();
  const [rows, setRows] = useState<EquipmentSummary[]>([]);
  const [name, setName] = useState("");
  const [uniqueId, setUniqueId] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      setRows(await api.listEquipment());
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    try {
      const created = await api.createEquipment({
        name,
        unique_id: uniqueId,
        kind: "INSTRUMENT",
      });
      setName("");
      setUniqueId("");
      navigate(`/metro/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>PyMetro</h1>
          <p>Equipment register and metrological confirmation (ISO 10012).</p>
        </div>
        <button className="btn" type="button" onClick={() => void refresh()}>
          Refresh
        </button>
      </div>

      <form className="panel stack" onSubmit={onCreate} style={{ marginBottom: "1rem" }}>
        <div className="form-grid">
          <label>
            Name
            <input value={name} onChange={(e) => setName(e.target.value)} required />
          </label>
          <label>
            Unique ID
            <input value={uniqueId} onChange={(e) => setUniqueId(e.target.value)} />
          </label>
        </div>
        <div className="toolbar">
          <button className="btn btn-primary" type="submit">
            Add equipment
          </button>
        </div>
      </form>

      {error && <p className="error">{error}</p>}
      {loading ? (
        <p className="muted">Loading…</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>ID</th>
                <th>Kind</th>
                <th>Status</th>
                <th>Cal due</th>
                <th>Monitor</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={row.id}
                  className="row-link"
                  onClick={() => navigate(`/metro/${row.id}`)}
                >
                  <td>{row.name}</td>
                  <td>{row.unique_id || "—"}</td>
                  <td>{row.kind}</td>
                  <td>{row.status}</td>
                  <td>{row.calibration_due ?? "—"}</td>
                  <td>
                    <span className={`badge ${statusBadge(row.monitor_status)}`}>
                      {row.monitor_status}
                    </span>
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={6} className="muted">
                    No equipment yet. Add one or run <code>python scripts/seed_demo.py</code>.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
