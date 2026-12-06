<<<<<<< HEAD
# LabSuite (IWLab97)

[![License: MIT](https://img.shields.io/badge/License-MIT-2dd4a8.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![CI](https://github.com/IWLab97/LabSuite/actions/workflows/ci.yml/badge.svg)](https://github.com/IWLab97/LabSuite/actions/workflows/ci.yml)

Desktop suite for **ISO 10012** measurement management — with **ISO/IEC 17025** equipment hooks.  
Local-first: **Tauri + React** UI, **Python FastAPI** sidecar, **SQLite** domain packages.

![PyMetro equipment register](docs/screenshots/pymetro-list.png)

## Why

Accredited and industrial labs need more than a spreadsheet for measuring equipment: confirmation against intended use, overdue isolation, traceability and audit. LabSuite shows a clean architecture you can run, read and extend.

## Modules

| Module | Status | Role |
|--------|--------|------|
| **PyMetro** | Live | Equipment register, calibration, metrological confirmation |
| **PyCompetence** | Preview | Personnel competence for measurement processes |
| **PyMethod** | Preview | Method / measurement process guidance |
| **PyQMS** | Preview | QMS envelope around the MMS |

## Stack

- UI: Tauri 2 · Vite · React · TypeScript  
- API: FastAPI sidecar on `127.0.0.1:8787`  
- Domain: `packages/pymetro` (+ competence / method / qms for the next UI phases)  
- Data: local SQLite under `data/`

## Quick start

### 1. Python sidecar

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/seed_demo.py
python -m sidecar.main
```

API health: http://127.0.0.1:8787/api/health

### 2. Desktop UI (Vite)

```powershell
cd apps/desktop
npm install
npm run dev
```

Open http://localhost:1420

### 3. Tauri (optional)

Requires [Rust](https://rustup.rs/) and Visual Studio Build Tools (C++ / `link.exe` on PATH).

```powershell
cd apps/desktop
npm run tauri dev
```

## Sponsors

If this helps your lab or consulting practice, sponsor the project:

**[github.com/sponsors/IWLab97](https://github.com/sponsors/IWLab97)**

## Docs

- [Architecture](docs/architecture.md)
- [ISO 10012 focus](docs/iso10012.md)
- [Contributing](CONTRIBUTING.md)

## License

MIT — see [LICENSE](LICENSE).
=======
# LabSuite
>>>>>>> 19a0fd7842e29a8383381dddce46fc3a13e40057
