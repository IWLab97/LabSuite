import { NavLink, Route, Routes } from "react-router-dom";
import HubPage from "./pages/HubPage";
import ComingSoonPage from "./pages/ComingSoonPage";
import MetroListPage from "./pages/MetroListPage";
import MetroWorkspacePage from "./pages/MetroWorkspacePage";

export default function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <p className="brand-mark">IWLab97</p>
          <p className="brand-sub">ISO 10012 measurement suite</p>
        </div>
        <nav className="nav">
          <NavLink to="/" end>
            Hub
          </NavLink>
          <NavLink to="/metro">PyMetro</NavLink>
          <NavLink to="/competence">
            Competence <span className="soon">soon</span>
          </NavLink>
          <NavLink to="/method">
            Method <span className="soon">soon</span>
          </NavLink>
          <NavLink to="/qms">
            QMS <span className="soon">soon</span>
          </NavLink>
        </nav>
      </aside>
      <main className="main">
        <Routes>
          <Route path="/" element={<HubPage />} />
          <Route path="/metro" element={<MetroListPage />} />
          <Route path="/metro/:id" element={<MetroWorkspacePage />} />
          <Route
            path="/competence"
            element={
              <ComingSoonPage
                title="PyCompetence"
                blurb="Personnel competence and EQUIPMENT authorisations for measurement processes (ISO 10012 / ISO/IEC 17025 §6.2)."
              />
            }
          />
          <Route
            path="/method"
            element={
              <ComingSoonPage
                title="PyMethod"
                blurb="Measurement methods, resources and accreditation guidance linked to metrological confirmation."
              />
            }
          />
          <Route
            path="/qms"
            element={
              <ComingSoonPage
                title="PyQMS"
                blurb="Quality management envelope: documents, NC/CAPA, change and audits around the measurement management system."
              />
            }
          />
        </Routes>
      </main>
    </div>
  );
}
