import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ModuleInfo } from "../api";

export default function HubPage() {
  const [modules, setModules] = useState<ModuleInfo[]>([]);
  const [apiOk, setApiOk] = useState<boolean | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await api.health();
        if (!cancelled) setApiOk(true);
        const mods = await api.modules();
        if (!cancelled) setModules(mods);
      } catch (err) {
        if (!cancelled) {
          setApiOk(false);
          setError(err instanceof Error ? err.message : String(err));
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div>
      <section className="hero">
        <h1>Laboratory measurement management</h1>
        <p>
          Desktop suite aligned with ISO 10012 and ISO/IEC 17025 §6.4–6.5:
          equipment metrology first, competence, methods and QMS next.
        </p>
      </section>
      {apiOk === false && (
        <p className="error">
          Sidecar offline ({error}). Start with{" "}
          <code>python -m sidecar.main</code> on port 8787.
        </p>
      )}
      {apiOk && <p className="muted">API connected · local SQLite only</p>}
      <div className="grid-modules" style={{ marginTop: "1.25rem" }}>
        {modules.map((mod) => {
          const available = mod.status === "available";
          const to =
            mod.id === "pymetro"
              ? "/metro"
              : mod.id === "pycompetence"
                ? "/competence"
                : mod.id === "pymethod"
                  ? "/method"
                  : "/qms";
          return (
            <Link key={mod.id} to={to} className="module-card">
              <span className={`badge ${available ? "badge-ok" : "badge-soon"}`}>
                {available ? "Live" : "Coming soon"}
              </span>
              <h2>{mod.name}</h2>
              <p>{mod.summary}</p>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
