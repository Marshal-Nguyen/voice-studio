use std::sync::{Arc, Mutex, mpsc};

use anyhow::bail;
use mimvox_api::Hub;
use mimvox_engine_client::{EngineClient, EngineConfig, EngineMsg, SpawnOptions};
use mimvox_licence::Mode;
use tokio::sync::oneshot;

/// An engine that has not said hello yet.
pub struct Starting {
    /// Dropped before `held`: the engine's reader waits for it, and the end of the engine waits for the reader.
    let_in: mpsc::Sender<()>,
    /// A Commercial engine, kept from the API until its hello says that it is one.
    held: Option<EngineClient>,
    licence: oneshot::Receiver<Option<String>>,
}

fn name(licence: Option<&str>) -> String {
    licence.map_or("Personal mode".to_owned(), |label| format!("Commercial mode under licence {label}"))
}

fn label(mode: Mode) -> Option<String> {
    match mode {
        Mode::Commercial { number } => Some(mimvox_licence::label(number)),
        Mode::Personal => None,
    }
}

pub fn start(cfg: &EngineConfig, hub: &Hub, mode: Mode) -> anyhow::Result<Starting> {
    let (tell, licence) = oneshot::channel();
    let (let_in, wait) = mpsc::channel();
    let first = Mutex::new(Some((tell, wait)));
    let show = hub.sink();
    let sink = move |client, msg: EngineMsg| {
        let first = match msg {
            EngineMsg::Ready(_) | EngineMsg::Exited { .. } => first.lock().unwrap_or_else(|e| e.into_inner()).take(),
            _ => None,
        };
        if let (Some((tell, wait)), EngineMsg::Ready(hello)) = (first, &msg) {
            let runs_as = hello.commercial.then(|| hello.licence.clone().unwrap_or_default());
            if tell.send(runs_as).is_err() || wait.recv().is_err() {
                return;
            }
        }
        show(client, msg);
    };
    let commercial = match mode {
        Mode::Commercial { number } => Some(number),
        Mode::Personal => None,
    };
    let engine = EngineClient::spawn_with(cfg, Arc::new(sink), SpawnOptions { own_process_group: true, commercial })?;
    let held = if commercial.is_some() {
        Some(engine)
    } else {
        hub.attach(engine);
        let _ = let_in.send(());
        None
    };
    Ok(Starting { let_in, held, licence })
}

impl Starting {
    /// False when the engine ended before its hello.
    pub async fn confirm(self, hub: &Hub, mode: Mode) -> anyhow::Result<bool> {
        // Locals are dropped last to first: `let_in` before `held`, as in the struct.
        let Starting { held, licence, let_in } = self;
        let Ok(runs_as) = licence.await else { return Ok(false) };
        let wanted = label(mode);
        if runs_as != wanted {
            drop(let_in);
            bail!("the engine runs in {}, not in {}", name(runs_as.as_deref()), name(wanted.as_deref()));
        }
        if let Some(engine) = held {
            hub.attach(engine);
        }
        let _ = let_in.send(());
        Ok(true)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::supervise;
    use mimvox_engine_client::path::FullPath;
    use serde_json::{Value, json};
    use std::path::{Path, PathBuf};
    use std::time::Duration;
    use tokio_util::sync::CancellationToken;

    const WAIT: Duration = Duration::from_secs(20);
    const COMMERCIAL: Mode = Mode::Commercial { number: 427193 };

    struct Run {
        dir: tempfile::TempDir,
        hub: Hub,
        stop: CancellationToken,
        end: tokio::task::JoinHandle<anyhow::Result<()>>,
    }

    fn python() -> PathBuf {
        std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default())
            .flat_map(|d| ["python3", "python", "python.exe"].map(|n| d.join(n)))
            .filter(|p| p.is_file())
            .find(|p| std::process::Command::new(p).arg("--version").output().is_ok_and(|o| o.status.success()))
            .expect("python3 on PATH")
    }

    impl Run {
        fn new(mode: Mode, says: Option<&str>) -> Self {
            let dir = tempfile::tempdir().unwrap();
            let data = dir.path().join("data");
            std::fs::create_dir(&data).unwrap();
            if let Some(says) = says {
                std::fs::write(data.join("says"), says).unwrap();
            }
            let python = python().display().to_string().replace('\\', "/");
            let runtime = dir.path().join("runtime.toml");
            std::fs::write(&runtime, format!("[python]\nengine = \"{python}\"\n")).unwrap();
            let cfg = EngineConfig {
                runtime_toml: FullPath::full(runtime).unwrap(),
                engine_src: FullPath::full(Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fake_engine_src"))
                    .unwrap(),
                data_dir: FullPath::full(data).unwrap(),
            };
            let (hub, exits) = Hub::new();
            let starting = start(&cfg, &hub, mode).unwrap();
            let stop = CancellationToken::new();
            let end = tokio::spawn(supervise(hub.clone(), cfg, mode, starting, exits, stop.clone()));
            Run { dir, hub, stop, end }
        }

        fn noted(&self, name: &str) -> String {
            std::fs::read_to_string(self.dir.path().join("data").join(name)).unwrap_or_default()
        }

        async fn fails(&mut self) -> String {
            tokio::time::timeout(WAIT, &mut self.end).await.expect("goes on").unwrap().unwrap_err().to_string()
        }

        async fn ready(
            &self,
            events: &mut tokio::sync::broadcast::Receiver<std::sync::Arc<mimvox_api::EngineEvent>>,
        ) -> Value {
            tokio::time::timeout(WAIT, async {
                loop {
                    let event = events.recv().await.unwrap();
                    if event.event == "ready" {
                        return event.data.clone();
                    }
                }
            })
            .await
            .expect("no ready")
        }

        async fn finish(self) {
            self.stop.cancel();
            self.end.abort();
            let engine = self.hub.take_engine();
            tokio::task::spawn_blocking(move || drop(engine)).await.unwrap();
        }
    }

    #[tokio::test]
    async fn the_engine_runs_in_the_mode_of_the_service_also_when_it_starts_again() {
        for (mode, licence) in [(COMMERCIAL, json!("MVX-0427193")), (Mode::Personal, Value::Null)] {
            let run = Run::new(mode, None);
            let mut events = run.hub.subscribe();
            for _ in 0..2 {
                let hello = run.ready(&mut events).await;
                assert_eq!(hello["commercial"], mode != Mode::Personal);
                assert_eq!(hello["licence"], licence);
                assert_eq!(run.hub.call("hello", json!({})).await.unwrap()["licence"], licence);
                run.hub.call("shutdown", json!({})).await.unwrap();
            }
            assert!(!run.end.is_finished());
            run.finish().await;
        }
    }

    #[tokio::test]
    async fn an_engine_in_another_mode_ends_the_service() {
        for (mode, says) in [(COMMERCIAL, "personal"), (COMMERCIAL, "MVX-0000007"), (Mode::Personal, "MVX-0427193")] {
            let mut run = Run::new(mode, Some(says));
            let mut events = run.hub.subscribe();
            let why = run.fails().await;
            assert!(why.contains("runs in"), "{why}");
            if mode != Mode::Personal {
                assert_eq!(run.hub.call("hello", json!({})).await.unwrap_err().code, "not_ready");
                assert_eq!(run.noted("asked").trim_end(), "shutdown", "nothing but the end was asked of it");
                while let Ok(event) = events.try_recv() {
                    assert_ne!(event.event, "ready", "{says}");
                }
            }
            run.finish().await;
        }
    }

    #[tokio::test]
    async fn an_engine_that_refuses_commercial_mode_ends_the_service_at_once() {
        let mut run = Run::new(COMMERCIAL, Some("refuses"));
        let why = run.fails().await;
        assert!(why.contains("does not start in Commercial mode"), "{why}");
        assert!(run.hub.take_engine().is_none());
    }

    #[tokio::test]
    async fn a_hello_after_the_stop_does_not_hold_it_up() {
        let run = Run::new(COMMERCIAL, Some("late"));
        while run.noted("started").is_empty() {
            tokio::time::sleep(Duration::from_millis(20)).await;
        }
        let since = std::time::Instant::now();
        run.end.abort();
        assert!(run.end.await.unwrap_err().is_cancelled());
        assert!(since.elapsed() < Duration::from_millis(1500), "took {:?}", since.elapsed());
    }

    #[tokio::test]
    async fn nothing_reaches_a_commercial_engine_before_its_hello() {
        let run = Run::new(COMMERCIAL, Some("silent"));
        tokio::time::timeout(WAIT, async {
            while run.noted("started").is_empty() {
                tokio::time::sleep(Duration::from_millis(20)).await;
            }
        })
        .await
        .unwrap();
        assert_eq!(run.hub.call("tts.generate", json!({})).await.unwrap_err().code, "not_ready");
        run.finish().await;
    }
}
