#![cfg(feature = "client")]

use axum::extract::State as AxState;
use axum::http::{StatusCode, header};
use axum::response::IntoResponse;
use axum::routing::post;
use axum::{Json, Router};
use ed25519_dalek::SigningKey;
use mimvox_licence::{Licence, Mode, Outcome, Receipt, State, Store, check, seal, take};
use serde_json::Value;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

const ID: &str = "lic-1";

fn key() -> SigningKey {
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    SigningKey::from_bytes(&seed)
}

fn licence() -> Licence {
    Licence { v: 1, id: ID.into(), number: 427193, name: "Ada".into(), issued: "2026-12-16".into() }
}

fn receipt(key: &SigningKey, licence: &str, device: &str, state: State) -> String {
    seal(&Receipt { v: 1, licence: licence.into(), device: device.into(), state, at: "now".into() }, key)
}

struct Fixture {
    _dir: tempfile::TempDir,
    data: PathBuf,
    key: SigningKey,
    store: Store,
}

impl Fixture {
    fn new() -> Self {
        let dir = tempfile::tempdir().unwrap();
        let (data, config) = (dir.path().join("data"), dir.path().join("config"));
        let key = key();
        let store = Store::new(&data, &config);
        store.save_licence(&seal(&licence(), &key)).unwrap();
        store.device().unwrap();
        Fixture { _dir: dir, data, key, store }
    }

    fn keys(&self) -> Vec<ed25519_dalek::VerifyingKey> {
        vec![self.key.verifying_key()]
    }

    fn commercial(self) -> Self {
        let device = self.store.device().unwrap();
        self.store.save_receipt(&receipt(&self.key, ID, &device, State::Active)).unwrap();
        self.store.set_commercial(true).unwrap();
        assert_eq!(self.store.mode(&self.keys()), Mode::Commercial { number: 427193 });
        self
    }

    fn snapshot(&self) -> BTreeMap<PathBuf, Option<Vec<u8>>> {
        fn walk(dir: &Path, out: &mut BTreeMap<PathBuf, Option<Vec<u8>>>) {
            for entry in std::fs::read_dir(dir).into_iter().flatten().flatten() {
                let path = entry.path();
                if path.is_dir() {
                    out.insert(path.clone(), None);
                    walk(&path, out);
                } else {
                    out.insert(path.clone(), Some(std::fs::read(&path).unwrap()));
                }
            }
        }
        let mut out = BTreeMap::new();
        walk(self._dir.path(), &mut out);
        out
    }

    fn call(&self, server: &str, take: bool) -> Outcome {
        check(&self.store, &self.keys(), server, take)
    }
}

fn serve(router: Router) -> String {
    let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    listener.set_nonblocking(true).unwrap();
    let port = listener.local_addr().unwrap().port();
    std::thread::spawn(move || {
        let runtime = tokio::runtime::Builder::new_multi_thread().enable_all().build().unwrap();
        runtime.block_on(async move {
            let listener = tokio::net::TcpListener::from_std(listener).unwrap();
            axum::serve(listener, router).await.unwrap();
        });
    });
    format!("http://127.0.0.1:{port}")
}

fn fixed(status: StatusCode, content_type: &'static str, body: String) -> Router {
    Router::new().route(
        "/v1/check",
        post(move || {
            let body = body.clone();
            async move { (status, [(header::CONTENT_TYPE, content_type)], body) }
        }),
    )
}

#[derive(Clone)]
struct Seen {
    key: Arc<SigningKey>,
    state: State,
    requests: Arc<std::sync::Mutex<Vec<Value>>>,
}

async fn answer(AxState(seen): AxState<Seen>, Json(request): Json<Value>) -> impl IntoResponse {
    let device = request["device"].as_str().unwrap().to_owned();
    seen.requests.lock().unwrap().push(request);
    receipt(&seen.key, ID, &device, seen.state)
}

fn answering(key: &SigningKey, state: State) -> (Router, Seen) {
    let seen = Seen { key: Arc::new(key.clone()), state, requests: Default::default() };
    (Router::new().route("/v1/check", post(answer)).with_state(seen.clone()), seen)
}

fn refused() -> String {
    let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    format!("http://127.0.0.1:{}", listener.local_addr().unwrap().port())
}

#[test]
fn taking_makes_this_computer_active() {
    let f = Fixture::new();
    f.store.set_commercial(true).unwrap();
    assert_eq!(f.store.mode(&f.keys()), Mode::Personal);
    let (router, seen) = answering(&f.key, State::Active);
    assert_eq!(f.call(&serve(router), true), Outcome::Active);
    assert_eq!(f.store.mode(&f.keys()), Mode::Commercial { number: 427193 });
    let requests = seen.requests.lock().unwrap();
    assert_eq!(requests.len(), 1);
    let request = &requests[0];
    assert_eq!(request["v"], 1);
    assert_eq!(request["take"], true);
    assert_eq!(request["app"], env!("CARGO_PKG_VERSION"));
    assert_eq!(request["device"], f.store.device().unwrap());
    assert_eq!(request["licence"], std::fs::read_to_string(f.data.join("licence/licence")).unwrap());
}

#[test]
fn a_signed_moved_turns_it_off() {
    let f = Fixture::new().commercial();
    let (router, seen) = answering(&f.key, State::Moved);
    assert_eq!(f.call(&serve(router), false), Outcome::Moved);
    assert_eq!(f.store.mode(&f.keys()), Mode::Personal);
    assert_eq!(seen.requests.lock().unwrap()[0]["take"], false);
}

#[test]
fn a_signed_revoked_turns_it_off() {
    let f = Fixture::new().commercial();
    let (router, _) = answering(&f.key, State::Revoked);
    assert_eq!(f.call(&serve(router), false), Outcome::Revoked);
    assert_eq!(f.store.mode(&f.keys()), Mode::Personal);
}

#[test]
fn nothing_unsigned_turns_it_off() {
    let f = Fixture::new().commercial();
    let device = f.store.device().unwrap();
    let other = key();
    let moved = |key: &SigningKey, licence: &str, device: &str| {
        fixed(StatusCode::OK, "application/json", receipt(key, licence, device, State::Moved))
    };

    let target = Arc::new(AtomicUsize::new(0));
    let hits = target.clone();
    let behind = serve(Router::new().route(
        "/v1/check",
        post(move || {
            hits.fetch_add(1, Ordering::SeqCst);
            let body = receipt(&SigningKey::from_bytes(&[0; 32]), ID, "x", State::Moved);
            async move { body }
        }),
    ));
    let location = format!("{behind}/v1/check");
    let redirect = Router::new().route(
        "/v1/check",
        post(move || {
            let location = location.clone();
            async move { (StatusCode::TEMPORARY_REDIRECT, [(header::LOCATION, location)]) }
        }),
    );

    let big = "x".repeat(70 * 1024);
    let cases: Vec<(&str, String)> = vec![
        ("connection refused", refused()),
        ("500", serve(fixed(StatusCode::INTERNAL_SERVER_ERROR, "text/plain", "oops".into()))),
        ("404", serve(fixed(StatusCode::NOT_FOUND, "text/plain", "no".into()))),
        ("html page", serve(fixed(StatusCode::OK, "text/html", "<html>captive portal</html>".into()))),
        ("empty 200", serve(fixed(StatusCode::OK, "text/plain", String::new()))),
        ("another key", serve(moved(&other, ID, &device))),
        ("another device", serve(moved(&f.key, ID, &"b".repeat(32)))),
        ("another licence", serve(moved(&f.key, "lic-2", &device))),
        ("redirect", serve(redirect)),
        ("bad request without the error", serve(fixed(StatusCode::BAD_REQUEST, "text/html", "<html>".into()))),
        (
            "bad request with another error",
            serve(fixed(StatusCode::BAD_REQUEST, "application/json", r#"{"error":"bad"}"#.into())),
        ),
        ("body over the limit", serve(fixed(StatusCode::OK, "application/json", big))),
        ("plain http to a stranger", "http://licence.example.com".into()),
        ("plain http to a stranger by address", "http://192.0.2.1".into()),
        ("not an address", "not an address".into()),
        ("other scheme", "ftp://127.0.0.1".into()),
    ];
    for take in [false, true] {
        for (name, server) in &cases {
            let before = f.snapshot();
            let outcome = f.call(server, take);
            assert!(matches!(outcome, Outcome::Unreachable(_)), "{name}: {outcome:?}");
            assert_eq!(f.snapshot(), before, "{name}: files changed");
            assert_eq!(f.store.mode(&f.keys()), Mode::Commercial { number: 427193 }, "{name}");
        }
    }
    assert_eq!(target.load(Ordering::SeqCst), 0, "the redirect was followed");
}

#[test]
fn unreachable_says_why_without_private_text() {
    let f = Fixture::new();
    let device = f.store.device().unwrap();
    let text = std::fs::read_to_string(f.data.join("licence/licence")).unwrap();
    for server in [refused(), serve(fixed(StatusCode::INTERNAL_SERVER_ERROR, "text/plain", "oops".into()))] {
        let Outcome::Unreachable(reason) = f.call(&server, true) else { panic!() };
        assert!(!reason.is_empty());
        for private in [device.as_str(), "Ada", "427193", text.as_str()] {
            assert!(!reason.contains(private), "{reason}");
        }
    }
}

#[test]
fn a_bad_licence_is_not_accepted() {
    let f = Fixture::new().commercial();
    let before = f.snapshot();
    let router = fixed(StatusCode::BAD_REQUEST, "application/json", r#"{"error":"not_a_licence"}"#.into());
    assert_eq!(f.call(&serve(router), true), Outcome::NotAccepted);
    assert_eq!(f.snapshot(), before);
    assert_eq!(f.store.mode(&f.keys()), Mode::Commercial { number: 427193 });
}

#[test]
fn no_licence_is_not_accepted_without_a_request() {
    let dir = tempfile::tempdir().unwrap();
    let store = Store::new(&dir.path().join("data"), &dir.path().join("config"));
    let hits = Arc::new(AtomicUsize::new(0));
    let counted = hits.clone();
    let server = serve(Router::new().route(
        "/v1/check",
        post(move || {
            counted.fetch_add(1, Ordering::SeqCst);
            async { "" }
        }),
    ));
    let keys = [key().verifying_key()];
    assert_eq!(check(&store, &keys, &server, true), Outcome::NotAccepted);
    assert_eq!(hits.load(Ordering::SeqCst), 0);
    assert!(!dir.path().join("config").exists(), "nothing is written");

    let f = Fixture::new();
    assert_eq!(check(&f.store, &[key().verifying_key()], &server, true), Outcome::NotAccepted);
    assert_eq!(hits.load(Ordering::SeqCst), 0);
}

#[test]
fn a_receipt_that_cannot_be_saved() {
    let f = Fixture::new();
    std::fs::create_dir_all(f.data.join("licence/receipt")).unwrap();
    let before = f.snapshot();
    let (router, _) = answering(&f.key, State::Active);
    assert!(matches!(f.call(&serve(router), true), Outcome::Unreachable(_)));
    assert_eq!(f.snapshot(), before);

    for (state, outcome) in [(State::Moved, Outcome::Moved), (State::Revoked, Outcome::Revoked)] {
        let (router, _) = answering(&f.key, state);
        assert_eq!(f.call(&serve(router), false), outcome);
        assert_eq!(f.snapshot(), before);
    }
}

#[test]
fn a_trailing_slash_is_fine() {
    let f = Fixture::new();
    let (router, _) = answering(&f.key, State::Active);
    assert_eq!(f.call(&format!("{}/", serve(router)), true), Outcome::Active);
}

fn second(f: &Fixture) -> String {
    seal(&Licence { id: "lic-2".into(), number: 7, ..licence() }, &f.key)
}

#[test]
fn another_licence_replaces_the_old_one_only_when_active() {
    let f = Fixture::new().commercial();
    let before = f.snapshot();
    let reply =
        |state| fixed(StatusCode::OK, "application/json", receipt(&f.key, "lic-2", &f.store.device().unwrap(), state));
    for (server, expected) in [
        (serve(reply(State::Moved)), Outcome::Moved),
        (serve(reply(State::Revoked)), Outcome::Revoked),
        (
            serve(fixed(StatusCode::BAD_REQUEST, "application/json", r#"{"error":"not_a_licence"}"#.into())),
            Outcome::NotAccepted,
        ),
    ] {
        assert_eq!(take(&f.store, &f.keys(), &server, &second(&f)), expected);
        assert_eq!(f.snapshot(), before, "{expected:?}");
    }
    assert!(matches!(take(&f.store, &f.keys(), &refused(), &second(&f)), Outcome::Unreachable(_)));
    assert_eq!(f.snapshot(), before);
    assert_eq!(take(&f.store, &f.keys(), &serve(reply(State::Active)), &second(&f)), Outcome::Active);
    assert_eq!(f.store.mode(&f.keys()), Mode::Commercial { number: 7 });
}

#[test]
fn the_same_licence_taken_again_learns_that_it_is_revoked() {
    let f = Fixture::new().commercial();
    let (router, seen) = answering(&f.key, State::Revoked);
    assert_eq!(take(&f.store, &f.keys(), &serve(router), &seal(&licence(), &f.key)), Outcome::Revoked);
    assert_eq!(f.store.receipt_state(&f.keys()), Some(State::Revoked));
    assert_eq!(seen.requests.lock().unwrap()[0]["take"], true);
}

#[test]
fn a_file_that_is_no_licence_asks_nobody() {
    let f = Fixture::new().commercial();
    let before = f.snapshot();
    let (router, seen) = answering(&f.key, State::Active);
    assert_eq!(take(&f.store, &f.keys(), &serve(router), "{}"), Outcome::NotAccepted);
    assert!(seen.requests.lock().unwrap().is_empty());
    assert_eq!(f.snapshot(), before);
}
