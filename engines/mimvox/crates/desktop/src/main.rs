#![cfg_attr(all(not(debug_assertions), target_os = "windows"), windows_subsystem = "windows")]

#[cfg(feature = "self-update")]
mod apt;
mod audio;
#[cfg(target_os = "linux")]
mod desktop;
mod flavour;
mod i18n;
mod state;
#[cfg(feature = "appstore")]
mod storeruntime;
mod ui;
#[cfg(feature = "self-update")]
mod update;
#[cfg(feature = "appstore")]
mod weights;

use mimvox_engine_client as engine;
use rune::{App, AppSpec, Titlebar};
use state::AppState;

/// Noto Sans (SIL OFL, see assets/fonts/OFL.txt).
const NOTO_REGULAR: &[u8] = include_bytes!("../assets/fonts/NotoSans-Regular.ttf");
const NOTO_BOLD: &[u8] = include_bytes!("../assets/fonts/NotoSans-Bold.ttf");
const ICON_PNG: &[u8] = include_bytes!("../assets/icon.png");

/// AppRun points `PYTHONHOME` and the search paths into the image; child processes must not inherit them.
fn leave_appimage_env() {
    let Some(appdir) = std::env::var_os("APPDIR").filter(|_| std::env::var_os("APPIMAGE").is_some()) else { return };
    let appdir = std::path::PathBuf::from(appdir);
    let inside = |p: &std::path::Path| p.starts_with(&appdir);
    for var in [
        "PATH",
        "LD_LIBRARY_PATH",
        "PYTHONPATH",
        "XDG_DATA_DIRS",
        "PERLLIB",
        "QT_PLUGIN_PATH",
        "GST_PLUGIN_SYSTEM_PATH",
        "GST_PLUGIN_SYSTEM_PATH_1_0",
        "GSETTINGS_SCHEMA_DIR",
        "PYTHONHOME",
    ] {
        let Some(value) = std::env::var_os(var) else { continue };
        let kept: Vec<_> = std::env::split_paths(&value).filter(|p| !p.as_os_str().is_empty() && !inside(p)).collect();
        // SAFETY: called first thing in `main`, before any other thread exists.
        unsafe {
            match std::env::join_paths(&kept) {
                Ok(joined) if !kept.is_empty() => std::env::set_var(var, joined),
                _ => std::env::remove_var(var),
            }
        }
    }
    // SAFETY: as above.
    unsafe { std::env::remove_var("PYTHONDONTWRITEBYTECODE") };
}

/// The AppImage runtime's inherited fds (mount pipe, mount dir) keep an old image mounted while any child lives:
/// they stay open here but close on exec.
#[cfg(target_os = "linux")]
fn keep_appimage_fds_to_self() {
    if std::env::var_os("APPIMAGE").is_none() {
        return;
    }
    let Some(dir) = engine::path::FullPath::full("/proc/self/fd").ok().and_then(|d| d.read_dir().ok()) else { return };
    let fds: Vec<i32> = dir.filter_map(|(_, e)| e.file_name().to_str()?.parse().ok()).filter(|fd| *fd > 2).collect();
    for fd in fds {
        // SAFETY: fcntl on a descriptor number only reads and sets its flags; a stale number (the directory listing's own
        // descriptor, closed by now) fails with EBADF and is skipped.
        unsafe {
            let flags = libc::fcntl(fd, libc::F_GETFD);
            if flags >= 0 {
                libc::fcntl(fd, libc::F_SETFD, flags | libc::FD_CLOEXEC);
            }
        }
    }
}

/// The program `mimvox <first> ...` runs instead of the app. The App Store build has neither.
fn sibling(first: &std::ffi::OsStr) -> Option<&'static str> {
    match first.to_str()? {
        _ if flavour::APP_STORE => None,
        "serve" => Some("mimvox-server"),
        "mcp" => Some("mimvox-mcp"),
        _ => None,
    }
}

/// `mimvox serve ...` / `mimvox mcp ...`: the mimvox-server / mimvox-mcp next to this binary, with the remaining
/// arguments. An AppImage starts only its main binary, so this is how the bundled ones are reached.
fn run_sibling(name: &str, args: impl Iterator<Item = std::ffi::OsString>) -> ! {
    use engine::path::FullPath;
    // macOS reports a symlink's own path; dunce keeps Windows' canonical form free of \\?\.
    let exe = std::env::current_exe().ok().and_then(|p| FullPath::full(p).ok()).map(|p| p.canonicalize().unwrap_or(p));
    let file = format!("{name}{}", std::env::consts::EXE_SUFFIX);
    let bin = exe.and_then(|p| p.parent()?.child(&file).ok()).filter(|bin| bin.is_file());
    let Some((bin, Ok(mut cmd))) = bin.map(|bin| (bin.clone(), bin.command())) else {
        eprintln!("mimvox: {file} not found");
        std::process::exit(2);
    };
    cmd.args(args);
    #[cfg(unix)]
    let err = std::os::unix::process::CommandExt::exec(&mut cmd);
    #[cfg(not(unix))]
    let err = match cmd.status() {
        Ok(status) => std::process::exit(status.code().unwrap_or(1)),
        Err(e) => e,
    };
    eprintln!("mimvox: cannot start {}: {err}", bin.display());
    std::process::exit(126);
}

const APP_ID: &str = "io.github.tarpetos.mimvox";

fn tiling_wm() -> bool {
    if !cfg!(target_os = "linux") {
        return false;
    }
    let socket = ["I3SOCK", "SWAYSOCK", "HYPRLAND_INSTANCE_SIGNATURE", "NIRI_SOCKET"]
        .iter()
        .any(|v| std::env::var_os(v).is_some());
    let desktop = std::env::var("XDG_CURRENT_DESKTOP").unwrap_or_default().to_ascii_lowercase();
    socket
        || desktop.split(':').any(|d| {
            matches!(
                d,
                "i3" | "sway" | "hyprland" | "niri" | "bspwm" | "dwm" | "awesome" | "qtile" | "river" | "xmonad"
            )
        })
}

/// A window that only says the start cannot go on; which path and why are in the log.
fn refuse(bad: &engine::BadPath) {
    eprintln!("mimvox: {bad}");
    i18n::set(i18n::chosen(None));
    let _ = rune::set_app_icon(ICON_PNG);
    let spec = AppSpec::<ui::refusal::Refusal> {
        fonts: &[NOTO_REGULAR, NOTO_BOLD],
        families: ("Noto Sans", "Noto Sans"),
        ..AppSpec::new("Mimvox", (560.0, 200.0), ui::refusal::said, ui::refusal::view)
    };
    App::new(spec).run();
}

/// Without a display server the window library panics.
#[cfg(target_os = "linux")]
fn no_screen() -> bool {
    !["WAYLAND_DISPLAY", "WAYLAND_SOCKET", "DISPLAY"]
        .iter()
        .any(|v| std::env::var_os(v).is_some_and(|value| !value.is_empty()))
}

/// The licence files among the arguments of a launch. Links are left to `on_open_files`.
fn launched(args: Vec<std::ffi::OsString>, cwd: Option<&std::path::Path>) -> Vec<std::path::PathBuf> {
    let files = args.into_iter().filter(|arg| !arg.to_string_lossy().starts_with("file:"));
    files.map(|arg| cwd.map_or_else(|| arg.clone().into(), |cwd| cwd.join(&arg))).collect()
}

fn open_licence(s: &mut AppState, files: &[std::path::PathBuf]) {
    ui::licence::open_files(s, files);
    if let Some(app) = ui::events::app().filter(|_| !files.is_empty()) {
        app.open();
    }
}

fn main() {
    leave_appimage_env();
    let mut args = std::env::args_os().skip(1).peekable();
    // Before the AppImage fds turn close-on-exec: the program run in this process's place keeps the image mounted.
    if let Some(name) = args.peek().and_then(|a| sibling(a)) {
        args.next();
        run_sibling(name, args);
    }
    if args.peek().is_some_and(|a| a == "--version" || a == "-V") {
        println!("mimvox {}", env!("CARGO_PKG_VERSION"));
        return;
    }
    #[cfg(target_os = "linux")]
    if no_screen() && !rune::is_headless() {
        eprintln!(
            "mimvox: no screen found, so the window cannot open. On a server, run mimvox-server instead: \
             https://github.com/tarpetos/mimvox/blob/master/docs/usage.md#on-a-server"
        );
        std::process::exit(1);
    }
    #[cfg(target_os = "linux")]
    keep_appimage_fds_to_self();
    // Headless runs (snapshots, scripted recordings) may run beside the app.
    if !rune::is_headless() {
        if !rune::single_instance(APP_ID) {
            return;
        }
        #[cfg(windows)]
        engine::hold_app_mutex();
    }
    if let Err(bad) = engine::check_env() {
        return refuse(&bad);
    }
    i18n::use_saved();
    if let Ok(Some(data)) = engine::default_data_dir() {
        ui::handoff::clean_up(&data);
        #[cfg(feature = "appstore")]
        if let Some(resources) = engine::find_resources()
            && let Err(e) = storeruntime::connect(&resources, &data)
        {
            eprintln!("mimvox: cannot connect the bundled runtime: {e}");
        }
    }
    // Before `run`, so every window opened afterwards shows it.
    let _ = rune::set_app_icon(ICON_PNG);
    #[cfg(target_os = "linux")]
    {
        rune::set_app_id(desktop::app_id());
        if !rune::is_headless() {
            desktop::integrate();
        }
    }
    let opening = if rune::is_headless() { ui::winplace::Opening::default() } else { ui::winplace::opening() };
    let spec = AppSpec::<AppState> {
        min_size: Some((1040.0, 620.0)),
        scenes: ui::all_scenes(),
        fonts: &[NOTO_REGULAR, NOTO_BOLD],
        families: ("Noto Sans", "Noto Sans"),
        setup: Some(ui::shell::setup_icon),
        poll: Some(ui::shell::on_frame),
        on_key: Some(ui::on_key),
        ..AppSpec::new("Mimvox", opening.size, AppState::default, ui::view)
    };
    let titlebar =
        Titlebar::new(ui::shell::HEADER_HEIGHT).traffic_lights(18.0, (ui::shell::HEADER_HEIGHT - 14.0) / 2.0);
    let titlebar = if tiling_wm() { titlebar } else { titlebar.custom_caption(ui::caption::CELL) };
    // Rune cannot veto a close: the window only hides and `train::on_close` decides.
    // A maximized window is created at its saved place and never moved: moving it un-maximizes it.
    let mut options =
        rune::WindowOptions { transparent: cfg!(target_os = "linux") && !tiling_wm(), ..Default::default() };
    if opening.maximized {
        options.position = opening.position;
    }
    let app = App::new(spec)
        .window_options(options)
        .titlebar(titlebar)
        .keep_running()
        .maximized(opening.maximized)
        .on_window(ui::winplace::keep)
        .on_close(ui::train::on_close)
        .on_focus(ui::on_focus)
        .on_open_files(|s, files, _| open_licence(s, files))
        .on_open_args(|s, launch, _| open_licence(s, &launched(launch.args, launch.cwd.as_deref())))
        .on_frame_drawn(|_| ui::stats::count(&ui::stats::FRAMES));
    ui::events::init(app.handle());
    if !rune::is_headless() {
        let files = launched(std::env::args_os().skip(1).collect(), None);
        ui::events::post(move |s| open_licence(s, &files));
    }
    // Rune ends the process at once by default, and the work after `run` installs updates.
    rune::orderly_exit();
    match opening.position {
        _ if opening.maximized => {}
        Some(position) => app.handle().set_position(position),
        None if !rune::is_headless() => ui::shell::center_on_open(),
        None => {}
    }
    app.run();
    ui::setuprun::stop_on_exit();
    ui::api::stop_on_exit();
    if let Some(engine) = ui::train::take_closing_engine() {
        engine.shutdown();
    }
    // Only after the app and the engine are gone.
    #[cfg(feature = "self-update")]
    update::install_pending();
    ui::stats::write();
}

#[cfg(test)]
mod tests {
    #[test]
    #[cfg(feature = "appstore")]
    fn serve_and_mcp_are_not_there() {
        assert_eq!(super::sibling("serve".as_ref()), None);
        assert_eq!(super::sibling("mcp".as_ref()), None);
    }

    #[test]
    #[cfg(not(feature = "appstore"))]
    fn serve_and_mcp_start_their_programs() {
        assert_eq!(super::sibling("serve".as_ref()), Some("mimvox-server"));
        assert_eq!(super::sibling("mcp".as_ref()), Some("mimvox-mcp"));
        assert_eq!(super::sibling("--version".as_ref()), None);
    }
}
