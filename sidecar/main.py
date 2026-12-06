"""FastAPI entrypoint for the IWLab97 sidecar."""

from __future__ import annotations

import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from pycommon.paths import set_data_root
from pymetro.composition import build_services
from sidecar.metro_router import router as metro_router


def create_app(data_root: Path | None = None) -> FastAPI:
    root = data_root or Path(os.environ.get("IWLAB97_DATA", "data"))
    set_data_root(root)
    root.mkdir(parents=True, exist_ok=True)

    app = FastAPI(
        title="IWLab97 Sidecar",
        version="0.1.0",
        description="Local API for IWLab97 laboratory suite (ISO 10012)",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.metro = build_services()
    app.include_router(metro_router)

    @app.get("/api/health")
    def api_health() -> dict[str, str]:
        return {"status": "ok", "suite": "iwlab97"}

    @app.get("/api/modules")
    def modules() -> list[dict[str, str]]:
        return [
            {
                "id": "pymetro",
                "name": "PyMetro",
                "status": "available",
                "summary": "Equipment metrology & confirmation (ISO 10012)",
            },
            {
                "id": "pycompetence",
                "name": "PyCompetence",
                "status": "coming_soon",
                "summary": "Personnel competence for measurement processes",
            },
            {
                "id": "pymethod",
                "name": "PyMethod",
                "status": "coming_soon",
                "summary": "Measurement methods & accreditation guidance",
            },
            {
                "id": "pyqms",
                "name": "PyQMS",
                "status": "coming_soon",
                "summary": "Quality management envelope for the MMS",
            },
        ]

    return app


app = create_app()


def run() -> None:
    host = os.environ.get("IWLAB97_HOST", "127.0.0.1")
    port = int(os.environ.get("IWLAB97_PORT", "8787"))
    uvicorn.run("sidecar.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    run()
