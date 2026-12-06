use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::Manager;

struct SidecarState(Mutex<Option<Child>>);

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(SidecarState(Mutex::new(None)))
        .setup(|app| {
            let resource_dir = app
                .path()
                .resource_dir()
                .unwrap_or_else(|_| std::env::current_dir().unwrap());
            let sidecar = resource_dir.join("binaries").join(if cfg!(windows) {
                "iwlab97-sidecar.exe"
            } else {
                "iwlab97-sidecar"
            });

            // Prefer packaged sidecar; fall back to `python -m sidecar.main` in dev.
            let child = if sidecar.exists() {
                Command::new(sidecar).spawn().ok()
            } else {
                Command::new("python")
                    .args(["-m", "sidecar.main"])
                    .spawn()
                    .ok()
            };

            if let Some(state) = app.try_state::<SidecarState>() {
                *state.0.lock().unwrap() = child;
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { .. } = event {
                if let Some(state) = window.app_handle().try_state::<SidecarState>() {
                    if let Some(mut child) = state.0.lock().unwrap().take() {
                        let _ = child.kill();
                    }
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running IWLab97");
}
