use std::collections::{HashMap, HashSet};
use std::sync::{Arc, Mutex, MutexGuard, OnceLock};

use mimvox_engine_client::protocol::EngineError;
use mimvox_engine_client::{EngineClient, EngineMsg, EngineSink};
use serde_json::{Value, json};
use tokio::sync::{broadcast, mpsc, oneshot};

const EVENT_CAPACITY: usize = 4096;
/// The engine reads stdin lines of up to 64 MiB and treats a longer one as the end of its input.
pub const MAX_REQUEST_LINE: usize = 32 << 20;
/// The engine keeps the API's language apart from the app's, which shares the engine: English until a client of the
/// API calls `engine.language`.
const API_CLIENT: &str = "api";

/// One engine event, with the JSON line `/events` sends for it.
#[derive(Debug)]
pub struct EngineEvent {
    pub event: String,
    pub job: Option<String>,
    pub data: Value,
    pub json: String,
}

#[derive(Clone, Debug)]
pub struct EngineExit {
    pub client: u64,
    pub code: Option<i32>,
    pub stderr_tail: String,
}

pub type Reply = Result<Value, EngineError>;

struct Slot {
    /// `None` once the caller is gone, for a call whose answer names a job.
    tx: Option<oneshot::Sender<Reply>>,
    starts_job: bool,
}

#[derive(Default)]
struct Pending {
    slots: HashMap<(u64, u64), Slot>,
    /// Jobs the calls started, and those that ended while the answer that names them was still on its way.
    jobs: HashSet<(u64, String)>,
    ended: HashSet<(u64, String)>,
    exited: HashSet<u64>,
    /// Requests of several calls ([`Hub::hold`]).
    held: usize,
}

impl Pending {
    fn working(&self, client: u64) -> bool {
        self.held > 0 || self.slots.keys().any(|key| key.0 == client) || self.jobs.iter().any(|job| job.0 == client)
    }

    fn starting(&self) -> bool {
        self.slots.values().any(|slot| slot.starts_job)
    }

    fn answer(&mut self, key: (u64, u64), result: &Reply) -> Option<oneshot::Sender<Reply>> {
        let slot = self.slots.remove(&key)?;
        if slot.starts_job
            && let Some(job) = result.as_ref().ok().and_then(|v| v["job"].as_str())
        {
            let job = (key.0, job.to_owned());
            if !self.ended.remove(&job) {
                self.jobs.insert(job);
            }
        }
        if !self.starting() {
            self.ended.clear();
        }
        slot.tx
    }

    fn job_ended(&mut self, client: u64, job: &str) {
        let job = (client, job.to_owned());
        if !self.jobs.remove(&job) && self.starting() {
            self.ended.insert(job);
        }
    }

    /// True when the call counts no more; the job it starts does, whoever asked for it.
    fn abandon(&mut self, key: (u64, u64)) -> bool {
        match self.slots.get_mut(&key) {
            Some(slot) if slot.starts_job => {
                slot.tx = None;
                false
            }
            Some(_) => self.slots.remove(&key).is_some(),
            None => false,
        }
    }
}

/// The last event of a job.
fn ends_job(event: &str) -> bool {
    event == "redub.transcript"
        || [".done", "_done", ".error", "_error", ".paused"].iter().any(|end| event.ends_with(end))
}

struct Inner {
    engine: Mutex<Option<Arc<EngineClient>>>,
    pending: Mutex<Pending>,
    events: broadcast::Sender<Arc<EngineEvent>>,
    exits: mpsc::UnboundedSender<EngineExit>,
    freed: OnceLock<Box<dyn Fn() + Send + Sync>>,
}

/// Async front of an [`EngineClient`]: requests answered by id, every event broadcast, exits reported. Survives engine
/// restarts: [`Hub::attach`] the next client and callers carry on. The client may be shared with others that send
/// their own requests ([`Hub::tee_sink`]): answers to those are left to them.
#[derive(Clone)]
pub struct Hub(Arc<Inner>);

fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

fn exited_error() -> EngineError {
    EngineError::new("internal", "the engine exited before it answered")
}

impl Hub {
    pub fn new() -> (Self, mpsc::UnboundedReceiver<EngineExit>) {
        let (events, _) = broadcast::channel(EVENT_CAPACITY);
        let (exits, exits_rx) = mpsc::unbounded_channel();
        let inner =
            Inner { engine: Mutex::new(None), pending: Mutex::default(), events, exits, freed: OnceLock::new() };
        (Self(Arc::new(inner)), exits_rx)
    }

    /// The sink to spawn a client with; it holds the hub weakly, so a dropped hub ends nothing else.
    pub fn sink(&self) -> EngineSink {
        self.tee_sink(|_, _| {})
    }

    /// A sink that shows every message to the hub, then hands it to `then`: one engine for the hub and another user.
    pub fn tee_sink(&self, then: impl Fn(u64, EngineMsg) + Send + Sync + 'static) -> EngineSink {
        let weak = Arc::downgrade(&self.0);
        Arc::new(move |client, msg| {
            if let Some(inner) = weak.upgrade() {
                Hub(inner).observe(client, &msg);
            }
            then(client, msg);
        })
    }

    /// A client that already exited is dropped (releasing its data dir lock); its exit was reported already.
    pub fn attach(&self, client: EngineClient) {
        self.attach_shared(Arc::new(client));
    }

    /// [`Hub::attach`] for a client its owner keeps too; the hub lets go of it when it exits or on [`Hub::take_engine`].
    pub fn attach_shared(&self, client: Arc<EngineClient>) {
        let dead = {
            let p = lock(&self.0.pending);
            if p.exited.contains(&client.id()) { Some(client) } else { lock(&self.0.engine).replace(client) }
        };
        drop(dead);
    }

    pub fn take_engine(&self) -> Option<Arc<EngineClient>> {
        lock(&self.0.engine).take()
    }

    /// A call of [`Hub::call`] is open, a job one started runs, or a [`Hold`] is kept.
    pub fn working(&self) -> bool {
        let client = lock(&self.0.engine).as_ref().map(|e| e.id());
        client.is_some_and(|client| lock(&self.0.pending).working(client))
    }

    /// `then` runs when the hub's work ends without a message of the engine: a caller went away, a hold was dropped. Set once.
    pub fn on_freed(&self, then: impl Fn() + Send + Sync + 'static) {
        let _ = self.0.freed.set(Box::new(then));
    }

    /// Counts a request of several calls as one piece of work until the hold is dropped.
    pub fn hold(&self) -> Hold {
        lock(&self.0.pending).held += 1;
        Hold(self.clone())
    }

    fn tell_if_freed(&self) {
        if !self.working()
            && let Some(then) = self.0.freed.get()
        {
            then();
        }
    }

    pub fn subscribe(&self) -> broadcast::Receiver<Arc<EngineEvent>> {
        self.0.events.subscribe()
    }

    pub async fn call(&self, method: &str, params: Value) -> Reply {
        let size = method.len() + serde_json::to_string(&params).map_or(0, |s| s.len());
        if size > MAX_REQUEST_LINE {
            return Err(EngineError::new("too_large", format!("requests are limited to {MAX_REQUEST_LINE} bytes")));
        }
        let client =
            lock(&self.0.engine).clone().ok_or_else(|| EngineError::new("not_ready", "the engine is not running"))?;
        let key = (client.id(), client.reserve_id());
        let rx = {
            let mut p = lock(&self.0.pending);
            if p.exited.contains(&key.0) {
                return Err(exited_error());
            }
            let (tx, rx) = oneshot::channel();
            p.slots.insert(key, Slot { tx: Some(tx), starts_job: crate::docs::starts_job(method) });
            rx
        };
        let _abandon = Abandon { hub: self, key };
        client.request_as(key.1, Some(API_CLIENT), method, params);
        drop(client);
        rx.await.unwrap_or_else(|_| Err(exited_error()))
    }

    /// Builds nothing while no one listens.
    fn emit(&self, event: &str, job: Option<&String>, data: &Value) {
        if self.0.events.receiver_count() == 0 {
            return;
        }
        let json = json!({ "event": event, "job": job, "data": data }).to_string();
        let ev = EngineEvent { event: event.to_string(), job: job.cloned(), data: data.clone(), json };
        let _ = self.0.events.send(Arc::new(ev));
    }

    fn observe(&self, client: u64, msg: &EngineMsg) {
        match msg {
            EngineMsg::Ready(hello) => self.emit("ready", None, &hello.raw),
            EngineMsg::Event(ev) => {
                if let Some(job) = ev.job.as_deref().filter(|_| ends_job(&ev.event)) {
                    lock(&self.0.pending).job_ended(client, job);
                }
                self.emit(&ev.event, ev.job.as_ref(), &ev.data);
            }
            EngineMsg::Response { id, result } => {
                let waiting = lock(&self.0.pending).answer((client, *id), result);
                if let Some(tx) = waiting {
                    let _ = tx.send(result.clone());
                }
            }
            EngineMsg::Exited { code, stderr_tail } => {
                {
                    let mut p = lock(&self.0.pending);
                    p.exited.insert(client);
                    let keys: Vec<_> = p.slots.keys().filter(|k| k.0 == client).copied().collect();
                    for key in keys {
                        if let Some(tx) = p.slots.remove(&key).and_then(|slot| slot.tx) {
                            let _ = tx.send(Err(exited_error()));
                        }
                    }
                }
                let gone = {
                    let mut engine = lock(&self.0.engine);
                    if engine.as_ref().is_some_and(|e| e.id() == client) { engine.take() } else { None }
                };
                drop(gone);
                self.emit("engine.exited", None, &json!({ "code": code }));
                let _ = self.0.exits.send(EngineExit { client, code: *code, stderr_tail: stderr_tail.clone() });
            }
        }
    }
}

/// Forgets a call whose future was dropped, so its late answer is discarded.
struct Abandon<'a> {
    hub: &'a Hub,
    key: (u64, u64),
}

impl Drop for Abandon<'_> {
    fn drop(&mut self) {
        let gone = lock(&self.hub.0.pending).abandon(self.key);
        if gone {
            self.hub.tell_if_freed();
        }
    }
}

pub struct Hold(Hub);

impl Drop for Hold {
    fn drop(&mut self) {
        lock(&self.0.0.pending).held -= 1;
        self.0.tell_if_freed();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn oversized_requests_never_reach_the_engine() {
        let (hub, _exits) = Hub::new();
        let err = hub.call("tts.generate", json!({ "text": "a".repeat(MAX_REQUEST_LINE) })).await.unwrap_err();
        assert_eq!(err.code, "too_large");
        let err = hub.call("hello", json!({})).await.unwrap_err();
        assert_eq!(err.code, "not_ready");
    }

    #[test]
    fn a_job_that_ended_before_its_answer_is_not_waited_for() {
        let mut p = Pending::default();
        p.slots.insert((1, 1), Slot { tx: None, starts_job: true });
        p.job_ended(1, "job-1");
        p.answer((1, 1), &Ok(json!({ "job": "job-1" })));
        assert!(!p.working(1) && p.ended.is_empty());
        p.job_ended(1, "job-2");
        assert!(p.ended.is_empty(), "the app's own job");
        p.slots.insert((1, 2), Slot { tx: None, starts_job: true });
        p.answer((1, 2), &Ok(json!({ "job": "job-3" })));
        assert!(p.working(1) && !p.working(2), "the next engine does not know it");
    }

    #[test]
    fn every_job_has_an_event_that_ends_it() {
        let on_the_way = ["tts.chunk", "book.chapter", "voice.warm"];
        let table: Value = serde_json::from_str(crate::docs::TABLE).unwrap();
        for event in table["events"].as_array().unwrap().iter().filter(|e| e["job"] == true) {
            let name = event["name"].as_str().unwrap();
            assert_eq!(ends_job(name), !on_the_way.contains(&name) && !name.ends_with("progress"), "{name}");
        }
        for method in table["methods"].as_array().unwrap().iter().filter(|m| m["job"] == true) {
            let ends = method["events"].as_array().unwrap().iter().filter_map(Value::as_str).any(ends_job);
            assert!(ends && crate::docs::starts_job(method["name"].as_str().unwrap()), "{}", method["name"]);
        }
    }
}
