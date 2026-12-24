//! Runs mimvox-server with a licence in a home folder of its own, against tests/fake_engine_src.

use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};

struct Home {
    folder: &'static str,
    dir: tempfile::TempDir,
    server: String,
}

impl Home {
    fn new() -> Self {
        let dir = tempfile::tempdir().unwrap();
        std::fs::create_dir(dir.path().join("data")).unwrap();
        Home { folder: "data", dir, server: "http://127.0.0.1:1".into() }
    }

    fn data(&self) -> PathBuf {
        self.dir.path().join(self.folder)
    }

    fn command(&self, args: &[&str]) -> Command {
        let data = self.data();
        self.without_folder(&[&["--data-dir", data.to_str().unwrap()], args].concat())
    }

    fn without_folder(&self, args: &[&str]) -> Command {
        let mut cmd = Command::new(env!("CARGO_BIN_EXE_mimvox-server"));
        cmd.args(args)
            .env("XDG_DATA_HOME", self.dir.path().join("home/share"))
            .env("HOME", self.dir.path().join("home"))
            .env("XDG_CONFIG_HOME", self.dir.path().join("home/config"))
            .env("MIMVOX_LICENCE_SERVER", &self.server)
            .env("MIMVOX_RUNTIME", self.dir.path().join("runtime.toml"))
            .env("MIMVOX_ENGINE_SRC", Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fake_engine_src"))
            .env_remove("MIMVOX_API_TOKEN")
            .env_remove("MIMVOX_DATA")
            .env_remove("MIMVOX_COMPONENTS")
            .stdin(Stdio::null());
        cmd
    }

    fn run(&self, args: &[&str]) -> (Option<i32>, String, String) {
        let Output { status, stdout, stderr } = self.command(args).output().unwrap();
        (status.code(), String::from_utf8(stdout).unwrap(), String::from_utf8(stderr).unwrap())
    }
}

#[test]
fn a_build_without_a_key_has_no_commercial_mode() {
    if mimvox_licence::available() {
        return;
    }
    let home = Home::new();
    let none = "This build of mimvox-server has no commercial mode.";
    let (code, out, err) = home.run(&["licence", "status"]);
    assert_eq!((code, out.as_str()), (Some(0), "personal\n"));
    assert!(err.contains(none), "{err}");
    for args in [&["load", "x.json"][..], &["use", "commercial"], &["use", "personal"], &["remove"]] {
        let (code, out, err) = home.run(&[&["licence"], args].concat());
        assert_eq!((code, out.as_str()), (Some(1), ""), "{args:?}");
        assert!(err.contains(none), "{err}");
    }
    assert_eq!(std::fs::read_dir(home.data()).unwrap().count(), 0);
    assert!(!home.dir.path().join("home").exists());
}

#[cfg(feature = "licence-dev")]
mod with_a_key {
    use super::*;
    use axum::Json;
    use axum::extract::State as Shared;
    use axum::routing::post;
    use mimvox_licence::{Licence, Receipt, State, dev_signing_key, seal};
    use serde_json::Value;
    use std::io::{BufRead, BufReader, Lines};
    use std::process::{Child, ChildStderr};
    use std::sync::{Arc, Mutex};
    use std::time::{Duration, Instant};

    const WAIT: Duration = Duration::from_secs(20);
    const STEP: Duration = Duration::from_millis(20);

    type Active = Arc<Mutex<Option<String>>>;

    async fn check(Shared(active): Shared<Active>, Json(asked): Json<Value>) -> String {
        let device = asked["device"].as_str().unwrap().to_owned();
        let mut active = active.lock().unwrap();
        if active.is_none() || asked["take"] == true {
            *active = Some(device.clone());
        }
        let state = if active.as_ref() == Some(&device) { State::Active } else { State::Moved };
        seal(&Receipt { v: 1, licence: "id-7".into(), device, state, at: "now".into() }, &dev_signing_key())
    }

    async fn online(home: &mut Home) -> Active {
        let active = Active::default();
        let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
        home.server = format!("http://{}", listener.local_addr().unwrap());
        let app = axum::Router::new().route("/v1/check", post(check)).with_state(active.clone());
        tokio::spawn(async move { axum::serve(listener, app).await.unwrap() });
        active
    }

    fn licence_file(home: &Home) -> String {
        let licence =
            Licence { v: 1, id: "id-7".into(), number: 7, name: "Ada Lovelace".into(), issued: "2026-12-16".into() };
        let path = home.dir.path().join("file.json");
        std::fs::write(&path, seal(&licence, &dev_signing_key())).unwrap();
        path.display().to_string()
    }

    /// Windows gives every process the user's real settings folder, whatever its environment says.
    fn touches_the_user() -> bool {
        cfg!(windows) && std::env::var_os("CI").is_none()
    }

    fn python() -> String {
        ["python3", "python"]
            .iter()
            .filter_map(|name| Command::new(name).args(["-c", "import sys; print(sys.executable)"]).output().ok())
            .find(|out| out.status.success())
            .map(|out| String::from_utf8(out.stdout).unwrap().trim().replace('\\', "/"))
            .expect("python3 on PATH")
    }

    struct Service {
        lock: PathBuf,
        child: Child,
        lines: Lines<BufReader<ChildStderr>>,
        seen: String,
    }

    impl Service {
        fn start(home: &Home) -> Self {
            Self::run(home, home.command(&["--bind", "127.0.0.1:0"]))
        }

        fn run(home: &Home, mut command: Command) -> Self {
            let runtime = format!("[python]\nengine = \"{}\"\n", python());
            std::fs::write(home.dir.path().join("runtime.toml"), runtime).unwrap();
            let mut child = command.stderr(Stdio::piped()).spawn().unwrap();
            let lines = BufReader::new(child.stderr.take().unwrap()).lines();
            Service { lock: home.data().join("engine.lock"), child, lines, seen: String::new() }
        }

        fn until(&mut self, needles: &[&str]) {
            while !needles.iter().all(|n| self.seen.contains(n)) {
                let line = self.lines.next().unwrap_or_else(|| panic!("no {needles:?} in {}", self.seen)).unwrap();
                self.seen += &(line + "\n");
            }
        }

        /// The engine holds the lock too, so it is gone when the lock is free.
        fn stop(mut self) {
            if cfg!(unix) {
                Command::new("kill").arg(self.child.id().to_string()).status().unwrap();
                assert_eq!(self.child.wait().unwrap().code(), Some(0));
            } else {
                self.child.kill().unwrap();
                self.child.wait().unwrap();
            }
            let since = Instant::now();
            while std::fs::File::open(&self.lock).unwrap().try_lock().is_err() {
                assert!(since.elapsed() < WAIT, "the engine goes on");
                std::thread::sleep(STEP);
            }
        }

        fn fails(mut self, needles: &[&str]) {
            self.until(needles);
            assert_eq!(self.child.wait().unwrap().code(), Some(1));
            assert!(!self.seen.contains("ready on"), "{}", self.seen);
        }
    }

    impl Drop for Service {
        fn drop(&mut self) {
            let _ = self.child.kill();
            let _ = self.child.wait();
        }
    }

    #[tokio::test(flavor = "multi_thread")]
    async fn a_licence_is_loaded_used_and_moved_away() {
        if touches_the_user() {
            return;
        }
        let mut home = Home::new();
        let file = licence_file(&home);
        assert_eq!(home.run(&["licence", "status"]), (Some(0), "personal\n".into(), String::new()));
        let (code, _, err) = home.run(&["licence", "load", home.dir.path().join("none.json").to_str().unwrap()]);
        assert_eq!(code, Some(1));
        assert!(err.contains("cannot be opened"), "{err}");
        let (code, out, err) = home.run(&["licence", "load", &file]);
        assert_eq!((code, out.as_str()), (Some(1), ""));
        assert!(err.contains("--move") && err.contains("one computer at a time"), "{err}");
        let (code, _, err) = home.run(&["licence", "load", &file, "--move"]);
        assert_eq!(code, Some(1), "offline");
        assert!(err.contains("needs the internet"), "{err}");

        let active = online(&mut home).await;
        assert_eq!(home.run(&["licence", "load", &file, "--move"]).0, Some(0));
        let (code, out, _) = home.run(&["licence", "use", "commercial"]);
        assert_eq!(code, Some(0));
        assert!(out.contains("MVX-0000007") && out.contains("next start"), "{out}");
        assert!(home.run(&["licence", "status"]).1.starts_with("commercial\n"));

        *active.lock().unwrap() = Some("another".into());
        let mut service = Service::start(&home);
        service.until(&[
            "Commercial mode, licence MVX-0000007",
            "engine fake ready",
            "licence MVX-0000007 is used on another computer",
        ]);
        service.stop();
        let ways = ["is used on another computer", "licence use commercial --move", "licence use personal"];
        Service::start(&home).fails(&ways);
        assert_eq!(home.run(&["licence", "use", "commercial", "--move"]).0, Some(0));
        let mut service = Service::start(&home);
        service.until(&["engine fake ready"]);
        service.stop();
        assert_eq!(home.run(&["licence", "use", "personal"]).0, Some(0));
        let mut service = Service::start(&home);
        service.until(&["Personal mode", "engine fake ready"]);
        service.stop();
        let modes: Vec<String> = std::fs::read_to_string(home.data().join("started"))
            .unwrap()
            .lines()
            .map(|l| l.split(' ').nth(1).unwrap().to_owned())
            .collect();
        assert_eq!(modes, ["7", "7", "None"]);
        assert_eq!(home.run(&["licence", "remove"]).0, Some(0));
        assert_eq!(home.run(&["licence", "status"]).1, "personal\n");
    }

    #[tokio::test(flavor = "multi_thread")]
    async fn the_service_is_down_rather_than_personal() {
        if touches_the_user() {
            return;
        }
        let mut home = Home::new();
        let file = licence_file(&home);
        let _active = online(&mut home).await;
        assert_eq!(home.run(&["licence", "load", &file, "--move"]).0, Some(0));
        assert_eq!(home.run(&["licence", "use", "commercial"]).0, Some(0));
        for (says, why) in
            [("personal", "the engine runs in Personal mode"), ("refuses", "does not start in Commercial")]
        {
            std::fs::write(home.data().join("says"), says).unwrap();
            Service::start(&home).fails(&[why]);
        }

        std::fs::write(home.data().join("says"), "silent").unwrap();
        let mut service = Service::start(&home);
        service.until(&["listening on", "is confirmed"]);
        let since = Instant::now();
        while std::fs::read_to_string(home.data().join("started")).unwrap().lines().count() < 2 {
            assert!(since.elapsed() < WAIT);
            std::thread::sleep(STEP);
        }
        service.stop();
    }

    #[tokio::test(flavor = "multi_thread")]
    async fn commercial_mode_says_when_it_has_no_voice_model() {
        if touches_the_user() {
            return;
        }
        let mut home = Home::new();
        let file = licence_file(&home);
        let _active = online(&mut home).await;
        let installed = |list: &str| {
            let text = format!("[python]\nengine = \"python\"\n[setup]\ncomponents = {list}\n");
            std::fs::write(home.dir.path().join("runtime.toml"), text).unwrap();
        };
        let warned = |args: &[&str], docker: bool| {
            let mut command = home.command(args);
            if docker {
                command.env("MIMVOX_COMPONENTS", "omnivoice,training");
            }
            let out = command.output().unwrap();
            assert_eq!(out.status.code(), Some(0));
            String::from_utf8(out.stderr).unwrap()
        };
        installed(r#"["speech", "omnivoice", "ukrainian"]"#);
        for args in [&["licence", "load", &file, "--move"][..], &["licence", "use", "commercial"]] {
            let said = warned(args, false);
            assert!(said.contains("voxcpm, chatterbox, zonos, dots"), "{said}");
            let script = said.split_once(" python -B ").and_then(|(_, s)| s.split_once(" --data-dir ")).expect(&said).0;
            let script = script.trim_matches(['\'', '"']);
            assert!(said.contains("uv run --no-project --python 3.12 python -B "), "{said}");
            assert!(Path::new(script).is_file(), "{said}");
            assert!(said.contains("--add voxcpm") && !said.contains("MIMVOX_COMPONENTS"), "{said}");
            let said = warned(args, true);
            assert!(said.contains("MIMVOX_COMPONENTS: omnivoice,training,voxcpm"), "{said}");
            assert!(!said.contains("setup.py"), "{said}");
        }
        for args in [&["licence", "status"][..], &["licence", "use", "personal"]] {
            assert_eq!(warned(args, false), "");
        }
        installed(r#"["speech", "omnivoice", "zonos"]"#);
        assert_eq!(warned(&["licence", "use", "commercial"], false), "");
        std::fs::remove_file(home.dir.path().join("runtime.toml")).unwrap();
        assert_eq!(warned(&["licence", "use", "commercial"], false), "", "nothing is known");

        let seen = |hello: &str| {
            std::fs::write(home.data().join("hello"), hello).unwrap();
            let mut service = Service::start(&home);
            service.until(&["engine fake ready", "is confirmed"]);
            if hello.contains("[]") {
                service.until(&["voice model"]);
            }
            let seen = std::mem::take(&mut service.seen);
            service.stop();
            seen
        };
        let said = seen(r#"{"speech_models": [], "components_off": ["training"]}"#);
        assert!(said.contains("--add voxcpm"), "{said}");
        let said = seen(r#"{"speech_models": [], "components_off": ["omnivoice", "dots"]}"#);
        assert!(said.contains("turned off: dots") && !said.contains("--add"), "{said}");
        assert!(!seen(r#"{"speech_models": [{"id": "dots"}]}"#).contains("voice model"));
        assert_eq!(home.run(&["licence", "use", "personal"]).0, Some(0));
        std::fs::write(home.data().join("hello"), r#"{"speech_models": []}"#).unwrap();
        let mut service = Service::start(&home);
        service.until(&["engine fake ready"]);
        assert!(!service.seen.contains("voice model"), "{}", service.seen);
        service.stop();
    }

    /// The variables of the image, with `volume` in place of its /data.
    #[cfg(unix)]
    fn image(volume: &Path) -> Vec<(String, String)> {
        let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../docker/Dockerfile");
        let text = std::fs::read_to_string(file).unwrap();
        assert!(text.contains("\nVOLUME /data\n"));
        let set = text.lines().filter_map(|l| l.strip_prefix("ENV ")).flat_map(str::split_whitespace);
        set.map(|pair| {
            let (name, value) = pair.split_once('=').unwrap();
            let value = match value.strip_prefix("/data") {
                Some(rest) => format!("{}{rest}", volume.display()),
                None => value.to_owned(),
            };
            (name.to_owned(), value)
        })
        .collect()
    }

    /// A new container: the volume is all that is left of the one before.
    #[cfg(unix)]
    fn container(home: &Home, name: &str, args: &[&str]) -> Command {
        let own = home.dir.path().join(name);
        let mut command = home.without_folder(args);
        command.env("HOME", &own).env_remove("XDG_CONFIG_HOME").env_remove("XDG_DATA_HOME");
        for (name, value) in image(&home.data()) {
            // macOS knows no XDG_CONFIG_HOME; its settings folder follows HOME.
            if cfg!(target_os = "macos") && name == "XDG_CONFIG_HOME" {
                command.env("HOME", &value);
            }
            command.env(name, value);
        }
        command
    }

    #[cfg(unix)]
    #[tokio::test(flavor = "multi_thread")]
    async fn a_new_container_keeps_the_licence_of_its_volume() {
        use std::os::unix::fs::PermissionsExt;
        let mut home = Home::new();
        let file = licence_file(&home);
        let active = online(&mut home).await;
        for args in [&["licence", "load", &file, "--move"][..], &["licence", "use", "commercial"]] {
            let out = container(&home, "first", args).output().unwrap();
            assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
        }
        let device = active.lock().unwrap().clone();

        let out = container(&home, "second", &["licence", "status"]).output().unwrap();
        let said = String::from_utf8(out.stdout).unwrap();
        assert_eq!(said, "commercial\nLicence MVX-0000007 is active on this computer.\n");
        let mut service = Service::run(&home, container(&home, "third", &["--bind", "127.0.0.1:0"]));
        service.until(&["engine fake ready", "licence MVX-0000007 is confirmed"]);
        service.stop();
        assert_eq!(*active.lock().unwrap(), device);

        fn files(dir: &Path, found: &mut Vec<PathBuf>) {
            for entry in std::fs::read_dir(dir).unwrap() {
                let path = entry.unwrap().path();
                if path.is_dir() { files(&path, found) } else { found.push(path) }
            }
        }
        let mut kept = Vec::new();
        files(&home.data(), &mut kept);
        for name in ["licence/licence", "licence/receipt", "licence/mode", "mimvox/licence-device"] {
            let path = kept.iter().find(|p| p.ends_with(name)).unwrap_or_else(|| panic!("no {name} in {kept:?}"));
            assert_eq!(path.metadata().unwrap().permissions().mode() & 0o777, 0o600, "{name}");
        }
    }

    #[cfg(unix)]
    #[tokio::test(flavor = "multi_thread")]
    async fn every_advice_of_a_container_can_be_followed() {
        const RUN: &str = "docker compose run --rm mimvox mimvox-server licence ";
        const LOAD: &str = "docker compose run --rm -v \"<full path of the file>:/tmp/licence.json:ro\" mimvox \
                            mimvox-server licence load /tmp/licence.json";
        let mut home = Home::new();
        let file = licence_file(&home);
        let active = online(&mut home).await;
        let says = |said: &str, ways: &[&str]| {
            for way in ways {
                assert!(said.contains(way), "no {way:?} in {said}");
            }
            let rest = said.replace(LOAD, "").replace(RUN, "");
            assert!(!rest.contains("mimvox-server licence") && !rest.contains("--data-dir"), "{said}");
        };
        let run = |args: &[&str]| {
            let out = container(&home, "command", &[&["licence"], args].concat()).output().unwrap();
            String::from_utf8(out.stdout).unwrap() + &String::from_utf8(out.stderr).unwrap()
        };
        let serve = || Service::run(&home, container(&home, "service", &["--bind", "127.0.0.1:0"]));
        let refused = |ways: &[&str]| {
            let mut service = serve();
            service.until(ways);
            assert_eq!(service.child.wait().unwrap().code(), Some(1));
            says(&service.seen, ways);
            service.seen.clone()
        };
        let (take, switch, personal) =
            (format!("{RUN}use commercial --move"), format!("{RUN}use commercial"), format!("{RUN}use personal"));

        let other = home.dir.path().join("other").display().to_string();
        std::fs::create_dir(&other).unwrap();
        let out =
            container(&home, "command", &["--data-dir", &other, "licence", "use", "commercial"]).output().unwrap();
        let said = String::from_utf8(out.stderr).unwrap();
        assert!(said.contains(&format!("mimvox mimvox-server --data-dir {other} licence load /tmp/")), "{said}");
        says(&run(&["use", "commercial"]), &[LOAD]);
        says(&run(&["load", &file]), &["--move"]);
        says(&run(&["load", &file, "--move"]), &[&switch]);
        run(&["use", "commercial"]);
        *active.lock().unwrap() = Some("another".into());
        let mut service = serve();
        service.until(&["is used on another computer", "engine fake ready"]);
        says(&service.seen, &[&take, &personal]);
        service.stop();
        says(&run(&["status"]), &[&take, &personal]);
        refused(&[&take, &personal]);
        let kept = home.data().join("licence/licence");
        let text = std::fs::read(&kept).unwrap();
        std::fs::remove_file(&kept).unwrap();
        says(&run(&["status"]), &[LOAD, &personal]);
        refused(&[LOAD, &personal]);
        std::fs::write(&kept, text).unwrap();
        std::fs::write(home.data().join("licence/mode"), "comm").unwrap();
        says(&run(&["status"]), &[&switch, &personal]);
        says(&run(&["load", &file, "--move"]), &[&switch, &personal]);
        let said = refused(&[&switch, &personal]);

        let advised = said.split("To go on without").nth(1).and_then(|s| s.split_once("mimvox-server ")).unwrap().1;
        let args: Vec<&str> = advised.lines().next().unwrap().split(' ').collect();
        assert!(container(&home, "last", &args).status().unwrap().success());
        let mut service = serve();
        service.until(&["Personal mode", "engine fake ready"]);
        service.stop();
    }

    #[cfg(unix)]
    fn advised(home: &Home, stderr: &str) -> Command {
        let advice = stderr.lines().find_map(|l| l.split("To go on without").nth(1)).expect(stderr);
        let command = advice.split_once(": mimvox-server").unwrap().1;
        let mut sh = Command::new("sh");
        sh.arg("-c").arg(format!("{}{command}", env!("CARGO_BIN_EXE_mimvox-server")));
        for (name, value) in home.command(&[]).get_envs() {
            match value {
                Some(value) => sh.env(name, value),
                None => sh.env_remove(name),
            };
        }
        sh
    }

    #[cfg(unix)]
    #[tokio::test(flavor = "multi_thread")]
    async fn a_choice_that_cannot_be_read_stops_the_service() {
        use std::os::unix::fs::PermissionsExt;
        let mut home = Home::new();
        let file = licence_file(&home);
        let _active = online(&mut home).await;
        assert_eq!(home.run(&["licence", "load", &file, "--move"]).0, Some(0));
        assert_eq!(home.run(&["licence", "use", "commercial"]).0, Some(0));
        let (folder, mode) = (home.data().join("licence"), home.data().join("licence/mode"));
        let allow = |path: &Path, bits| std::fs::set_permissions(path, PermissionsExt::from_mode(bits)).unwrap();
        let refused = |why: &str| {
            let (code, out, err) = home.run(&["licence", "status"]);
            assert_eq!((code, out.as_str()), (Some(1), ""), "{err}");
            assert!(err.contains("cannot be read") && err.contains(why), "{err}");
            Service::start(&home).fails(&["cannot be read", why]);
        };
        for (path, bits) in [(&mode, 0o600), (&folder, 0o755)] {
            allow(path, 0);
            if std::fs::read_dir(path).is_ok() || std::fs::read(path).is_ok() {
                eprintln!("root reads everything");
                allow(path, bits);
                continue;
            }
            refused("ermission denied");
            allow(path, bits);
        }
        std::fs::write(&mode, "comm").unwrap();
        refused("");
        assert!(!home.data().join("started").exists(), "no engine ran");
    }

    #[cfg(unix)]
    #[test]
    fn the_advised_command_is_for_the_folder_of_the_service() {
        let mut home = Home::new();
        home.folder = "it's my \"data\" $HOME";
        std::fs::create_dir_all(home.data().join("licence")).unwrap();
        let mode = home.data().join("licence/mode");
        for by_variable in [false, true] {
            std::fs::write(&mode, "commercial").unwrap();
            let mut service = if by_variable {
                let mut command = home.without_folder(&["--bind", "127.0.0.1:0"]);
                command.env("MIMVOX_DATA", home.data());
                command
            } else {
                home.command(&["--bind", "127.0.0.1:0"])
            };
            std::fs::write(home.dir.path().join("runtime.toml"), "").unwrap();
            let out = service.output().unwrap();
            assert_eq!(out.status.code(), Some(1));
            let err = String::from_utf8(out.stderr).unwrap();
            assert!(err.contains(" --data-dir "), "{err}");
            assert!(advised(&home, &err).status().unwrap().success());
            assert!(!mode.exists(), "{err}");
        }

        let out = home.without_folder(&["licence", "use", "commercial"]).output().unwrap();
        let err = String::from_utf8(out.stderr).unwrap();
        assert!(err.contains("mimvox-server licence load FILE"), "the default folder needs no name: {err}");
    }
}
