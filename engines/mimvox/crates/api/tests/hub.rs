//! Hub against crates/desktop/examples/fake_engine.py.

use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use mimvox_api::Hub;
use mimvox_engine_client::path::FullPath;
use mimvox_engine_client::{EngineClient, EngineConfig, EngineMsg};
use serde_json::{Value, json};

fn python() -> PathBuf {
    let path = std::env::var_os("PATH").unwrap_or_default();
    std::env::split_paths(&path)
        .flat_map(|d| ["python3", "python", "python.exe"].map(|n| d.join(n)))
        // The first one that starts, as the tests write it: on Windows PATH can list a Store alias that does not.
        .filter(|p| p.is_file())
        .find(|p| {
            let p = p.display().to_string().replace('\\', "/");
            std::process::Command::new(p).arg("--version").output().is_ok_and(|o| o.status.success())
        })
        .expect("python3 on PATH")
}

fn config() -> EngineConfig {
    let dir = std::env::temp_dir().join(format!("mimvox-hub-{}", uuid::Uuid::new_v4()));
    std::fs::create_dir_all(dir.join("data")).unwrap();
    let python = python().display().to_string().replace('\\', "/");
    std::fs::write(dir.join("runtime.toml"), format!("[python]\nengine = \"{python}\"\n")).unwrap();
    let full = |p: &Path| FullPath::full(p).unwrap();
    EngineConfig {
        runtime_toml: full(&dir.join("runtime.toml")),
        engine_src: full(Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap())
            .join("desktop/examples/fake_engine_src"),
        data_dir: full(&dir.join("data")),
    }
}

#[tokio::test]
async fn a_client_that_exited_before_attach_is_dropped() {
    let cfg = config();
    let (hub, mut exits) = Hub::new();
    let client = EngineClient::spawn(&cfg, hub.sink()).unwrap();
    client.request("shutdown", json!({}));
    let exit = tokio::time::timeout(Duration::from_secs(20), exits.recv()).await.unwrap().unwrap();
    assert_eq!(exit.client, client.id());

    hub.attach(client);
    assert!(hub.take_engine().is_none());
    // Its data dir lock went with it.
    let next = EngineClient::spawn(&cfg, hub.sink()).unwrap();
    hub.attach(next);
    let hello = tokio::time::timeout(Duration::from_secs(20), hub.call("hello", json!({}))).await.unwrap().unwrap();
    assert_eq!(hello["version"], "0.1.0-fake");
    let _ = std::fs::remove_dir_all(cfg.data_dir.parent().unwrap());
}

/// A hub with the fake engine, shared with an app that keeps what the hub said at the end of every job.
struct Shared {
    hub: Hub,
    app: Arc<EngineClient>,
    ends: Arc<Mutex<Vec<bool>>>,
    freed: Arc<AtomicUsize>,
    data: FullPath,
}

impl Shared {
    fn new() -> Shared {
        let cfg = config();
        let hub = Hub::new().0;
        let ends = Arc::new(Mutex::new(Vec::new()));
        let (kept, seen) = (ends.clone(), hub.clone());
        let sink = hub.tee_sink(move |_, msg| {
            if matches!(&msg, EngineMsg::Event(ev) if ev.event == "tts.done") {
                kept.lock().unwrap().push(seen.working());
            }
        });
        let freed = Arc::new(AtomicUsize::new(0));
        let count = freed.clone();
        hub.on_freed(move || {
            count.fetch_add(1, Ordering::SeqCst);
        });
        let app = Arc::new(EngineClient::spawn(&cfg, sink).unwrap());
        hub.attach_shared(app.clone());
        Shared { hub, app, ends, freed, data: cfg.data_dir }
    }

    async fn job_ends(&self, events: &mut tokio::sync::broadcast::Receiver<Arc<mimvox_api::EngineEvent>>) {
        let done = async { while events.recv().await.unwrap().event != "tts.done" {} };
        tokio::time::timeout(Duration::from_secs(20), done).await.unwrap();
    }

    fn freed(&self) -> usize {
        self.freed.load(Ordering::SeqCst)
    }
}

impl Drop for Shared {
    fn drop(&mut self) {
        drop(self.hub.take_engine());
        self.app.shutdown();
        let _ = std::fs::remove_dir_all(self.data.parent().unwrap());
    }
}

/// Sends the call and leaves it open.
async fn begin(call: &mut std::pin::Pin<&mut impl Future<Output = mimvox_api::Reply>>) {
    let open = std::future::poll_fn(|cx| std::task::Poll::Ready(call.as_mut().poll(cx).is_pending())).await;
    assert!(open, "answered already");
}

/// Answered only after `voices.design_cancel`.
fn slow() -> Value {
    json!({ "text": "slow", "language": "en" })
}

fn speech() -> Value {
    json!({ "text": "One. Two.", "voice_id": "fake-voice" })
}

#[tokio::test]
async fn the_hub_works_while_a_call_or_its_job_runs() {
    let shared = Shared::new();
    let hub = &shared.hub;
    let mut events = hub.subscribe();
    hub.call("hello", json!({})).await.unwrap();
    assert!(!hub.working());

    let mut call = std::pin::pin!(hub.call("voices.design", slow()));
    begin(&mut call).await;
    assert!(hub.working(), "an open call");
    shared.app.request("voices.design_cancel", json!({}));
    assert_eq!(call.await.unwrap_err().code, "cancelled");
    assert!(!hub.working());

    let started = hub.call("tts.generate", speech()).await.unwrap();
    assert!(started["job"].is_string() && hub.working(), "a job");
    shared.job_ends(&mut events).await;
    assert!(!hub.working());
    assert_eq!(*shared.ends.lock().unwrap(), [false], "the app hears of the end after the hub");
    assert_eq!(shared.freed(), 0, "the app heard it from the engine");

    shared.app.request("tts.generate", speech());
    while events.recv().await.unwrap().event != "tts.chunk" {}
    assert!(!hub.working(), "the app's own job");
    shared.job_ends(&mut events).await;

    hub.call("tts.generate", speech()).await.unwrap();
    assert!(hub.working());
    drop(hub.take_engine());
    assert!(!hub.working(), "the engine is taken away");
}

#[tokio::test]
async fn a_client_that_goes_away_leaves_only_its_job() {
    let shared = Shared::new();
    let hub = &shared.hub;
    let mut events = hub.subscribe();
    hub.call("hello", json!({})).await.unwrap();
    {
        let mut call = std::pin::pin!(hub.call("voices.design", slow()));
        begin(&mut call).await;
        assert!(hub.working());
    }
    assert_eq!((hub.working(), shared.freed()), (false, 1), "nobody waits for the answer");
    {
        let mut call = std::pin::pin!(hub.call("tts.generate", speech()));
        begin(&mut call).await;
    }
    assert_eq!((hub.working(), shared.freed()), (true, 1), "the job starts all the same");
    shared.job_ends(&mut events).await;
    assert!(!hub.working());
}
