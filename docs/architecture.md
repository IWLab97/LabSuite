# Architecture

LabSuite keeps Python domain / application / infrastructure layers and exposes them through a local FastAPI sidecar to a Tauri + React UI.

```text
apps/desktop          React + Tauri shell
sidecar/              FastAPI local API
packages/pymetro      Equipment metrology (flagship)
packages/pycompetence Coming soon (UI)
packages/pymethod     Coming soon (UI)
packages/pyqms        Coming soon (UI)
packages/pycommon     Shared paths, exchange, workflow, identity
```

## Runtime

1. Tauri (or Vite) loads the React UI.
2. Sidecar serves `http://127.0.0.1:8787`.
3. UI calls `/api/metro/*`, mapped to `composition.build_services()` use cases.
4. SQLite lives under `data/databases/` (local only — never commit).

## ISO map

| Module | Normative focus |
|--------|-----------------|
| PyMetro | ISO 10012 measuring equipment & confirmation; ISO/IEC 17025 §6.4–6.5 |
| PyCompetence | Competence for measurement processes |
| PyMethod | Measurement processes / method resources |
| PyQMS | MMS documentation, change, audit envelope |

## Preview

![PyMetro list](screenshots/pymetro-list.png)
