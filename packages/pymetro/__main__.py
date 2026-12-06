"""Entry point — prefer the Tauri desktop app + sidecar."""

from __future__ import annotations


def main() -> None:
    print("IWLab97 PyMetro is served via the FastAPI sidecar.")
    print("Run: python -m sidecar.main")
    print("UI:  cd apps/desktop && npm run tauri dev")


if __name__ == "__main__":
    main()
