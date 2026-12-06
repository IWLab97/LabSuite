# Contributing

Thanks for helping improve LabSuite.

## Ground rules

- Open an issue before large design changes.
- Keep PRs focused; one concern per PR.
- Do **not** commit secrets, local databases, `.venv`, or `data/`.
- Code comments and identifiers in English; UI copy may stay English for the public demo.

## Local setup

Follow the Quick start in the [README](README.md). Run tests with:

```powershell
.\.venv\Scripts\Activate.ps1
pytest -q
```

Frontend:

```powershell
cd apps/desktop
npm install
npm run build
```

## Pull requests

1. Fork / branch from `main`
2. Add tests when changing the sidecar API
3. Ensure CI (Python + frontend build) stays green
