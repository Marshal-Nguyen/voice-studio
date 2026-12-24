use crate::{Licence, Receipt, State, Store, open};
use ed25519_dalek::VerifyingKey;
use std::io::Read;
use std::net::IpAddr;
use std::time::{Duration, Instant};

pub const SERVER: &str = "https://hevlich.com/mimvox/licence";

const TIMEOUT: Duration = Duration::from_secs(10);
const MAX_BODY: u64 = 64 * 1024;
/// Every licence of one buyer in one answer.
const MAX_SIGN_IN: u64 = 1024 * 1024;

const REQUEST_TIMED_OUT: &str = "the request timed out";
const NOT_CONNECTED: &str = "could not connect to the server";
const REQUEST_FAILED: &str = "the request failed";
const REPLY_TIMED_OUT: &str = "the reply timed out";
const REPLY_CUT: &str = "the reply could not be read";
const NO_ANSWER: &str = "the server did not answer in time";
const OFFLINE: [&str; 6] = [REQUEST_TIMED_OUT, NOT_CONNECTED, REQUEST_FAILED, REPLY_TIMED_OUT, REPLY_CUT, NO_ANSWER];

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Outcome {
    Active,
    Moved,
    Revoked,
    NotAccepted,
    /// An English technical reason for the log, never a licence, a name or a device id. With `take` the server may
    /// already have moved the licence to this computer; asking again is safe.
    Unreachable(String),
}

impl Outcome {
    /// The connection failed, not the server or this computer.
    pub fn offline(&self) -> bool {
        matches!(self, Outcome::Unreachable(why) if OFFLINE.contains(&why.as_str()))
    }
}

pub fn server() -> String {
    #[cfg(feature = "licence-dev")]
    if let Ok(server) = std::env::var("MIMVOX_LICENCE_SERVER") {
        return server;
    }
    SERVER.to_owned()
}

/// Blocking; call it on a thread of its own. Only a valid receipt for this licence and device is saved, and only
/// here: the worker thread of the exchange never writes.
pub fn check(store: &Store, keys: &[VerifyingKey], server: &str, take: bool) -> Outcome {
    check_with(store, keys, server, take, TIMEOUT, |url, body| exchange(url, body, TIMEOUT, MAX_BODY))
}

/// Blocking, as [`check`]. Takes the licence in `text` for this computer. The stored licence and its receipt stay
/// until the server confirms the new one as active.
pub fn take(store: &Store, keys: &[VerifyingKey], server: &str, text: &str) -> Outcome {
    let Ok(licence) = open::<Licence>(text, keys) else { return Outcome::NotAccepted };
    let (device, _lock) = match begin(store, TIMEOUT) {
        Ok(begun) => begun,
        Err(outcome) => return outcome,
    };
    let ask = |url, body| exchange(url, body, TIMEOUT, MAX_BODY);
    let (state, receipt) = match ask_server(&device, keys, (&licence, text), server, true, TIMEOUT, ask) {
        Ok(answer) => answer,
        Err(outcome) => return outcome,
    };
    let saved = if state == State::Active {
        store.replace(text, &receipt)
    } else if store.licence(keys).is_some_and(|stored| stored.id == licence.id) {
        store.save_receipt(&receipt)
    } else {
        Ok(())
    };
    settled(state, saved)
}

/// Why an App Store purchase has no licence number of its own yet.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NoNumber {
    TestPurchase,
    Refused,
    Unreachable(String),
}

/// Blocking. The licence for an App Store purchase, which Apple signed as `transaction`. `known` is the sealed
/// licence stored for this purchase: a server that lost it takes it back.
pub fn apple_number(
    keys: &[VerifyingKey],
    server: &str,
    transaction: &str,
    known: Option<&str>,
) -> Result<(Licence, String), NoNumber> {
    apple_number_within(keys, server, transaction, known, TIMEOUT)
}

fn apple_number_within(
    keys: &[VerifyingKey],
    server: &str,
    transaction: &str,
    known: Option<&str>,
    timeout: Duration,
) -> Result<(Licence, String), NoNumber> {
    let request = serde_json::json!({ "transaction": transaction, "licence": known });
    let ask = move |url, body| exchange(url, body, timeout, MAX_BODY);
    match post(server, "/v1/apple", &request, timeout, ask).map_err(NoNumber::Unreachable)? {
        (200, body) => field(&body, "licence")
            .and_then(|text| Some((open::<Licence>(&text, keys).ok()?, text)))
            .ok_or_else(|| NoNumber::Unreachable("the reply is not a signed licence".to_owned())),
        (409, body) if error_code(&body).as_deref() == Some("test_purchase") => Err(NoNumber::TestPurchase),
        (400 | 410, body) if error_code(&body).is_some() => Err(NoNumber::Refused),
        (status, _) => Err(NoNumber::Unreachable(format!("the server answered {status}"))),
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum SignIn {
    /// The buyer's sealed licences, the newest first.
    Licences(Vec<String>),
    WrongCode,
    Unreachable(String),
}

/// Blocking. Asks for a code by e-mail. The answer is the same for an address without a licence.
pub fn request_code(server: &str, email: &str) -> Result<(), String> {
    let request = serde_json::json!({ "email": email });
    match post(server, "/v1/signin", &request, TIMEOUT, |url, body| exchange(url, body, TIMEOUT, MAX_BODY))? {
        (202, _) => Ok(()),
        (status, _) => Err(format!("the server answered {status}")),
    }
}

/// Blocking.
pub fn enter_code(server: &str, email: &str, code: &str) -> SignIn {
    let request = serde_json::json!({ "email": email, "code": code });
    let ask = |url, body| exchange(url, body, TIMEOUT, MAX_SIGN_IN);
    match post(server, "/v1/signin/code", &request, TIMEOUT, ask) {
        Err(why) => SignIn::Unreachable(why),
        Ok((403, body)) if error_code(&body).as_deref() == Some("wrong_code") => SignIn::WrongCode,
        Ok((200, body)) => {
            #[derive(serde::Deserialize)]
            struct Answer {
                licences: Vec<String>,
            }
            serde_json::from_str::<Answer>(&body).map_or_else(
                |_| SignIn::Unreachable("the reply is not a list of licences".to_owned()),
                |a| SignIn::Licences(a.licences),
            )
        }
        Ok((status, _)) => SignIn::Unreachable(format!("the server answered {status}")),
    }
}

/// Blocking, as [`take`], but never takes a licence from another computer: the first of `texts` that no other one
/// uses. When all are used elsewhere, the first is stored as moved, for [`check`] with `take`.
pub fn take_free(store: &Store, keys: &[VerifyingKey], server: &str, texts: &[String]) -> Outcome {
    let (device, _lock) = match begin(store, TIMEOUT) {
        Ok(begun) => begun,
        Err(outcome) => return outcome,
    };
    let mut moved = None;
    let mut last = Outcome::NotAccepted;
    for text in texts {
        let Ok(licence) = open::<Licence>(text, keys) else { continue };
        let ask = |url, body| exchange(url, body, TIMEOUT, MAX_BODY);
        match ask_server(&device, keys, (&licence, text), server, false, TIMEOUT, ask) {
            Ok((State::Active, receipt)) => return settled(State::Active, store.replace(text, &receipt)),
            Ok((State::Moved, receipt)) => moved = moved.or(Some((text, receipt))),
            Ok((State::Revoked, _)) => last = Outcome::Revoked,
            Err(outcome) => last = outcome,
        }
    }
    let Some((text, receipt)) = moved else { return last };
    match store.replace(text, &receipt) {
        Ok(()) => Outcome::Moved,
        Err(_) => unreachable("the licence could not be saved"),
    }
}

/// The device id and the lock that keeps an older answer from replacing a newer one.
fn begin(store: &Store, limit: Duration) -> Result<(String, std::fs::File), Outcome> {
    let failed = |e: std::io::Error, why| {
        let busy = e.kind() == std::io::ErrorKind::TimedOut;
        unreachable(if busy { "another Mimvox program is asking the server" } else { why })
    };
    let device = store.device_within(limit).map_err(|e| failed(e, "the device id is unavailable"))?;
    let lock = store.lock(limit).map_err(|e| failed(e, "the settings folder cannot be used"))?;
    Ok((device, lock))
}

fn settled(state: State, saved: std::io::Result<()>) -> Outcome {
    match state {
        State::Active if saved.is_err() => unreachable("the receipt could not be saved"),
        State::Active => Outcome::Active,
        State::Moved => Outcome::Moved,
        State::Revoked => Outcome::Revoked,
    }
}

fn unreachable(reason: &str) -> Outcome {
    Outcome::Unreachable(reason.to_owned())
}

fn is_loopback(host: &str) -> bool {
    host == "localhost" || host.trim_matches(['[', ']']).parse::<IpAddr>().is_ok_and(|ip| ip.is_loopback())
}

fn endpoint(server: &str, path: &str) -> Result<reqwest::Url, &'static str> {
    let url = reqwest::Url::parse(server).map_err(|_| "the server address is not a URL")?;
    match url.scheme() {
        "https" => {}
        "http" if url.host_str().is_some_and(is_loopback) => {}
        _ => return Err("the server address is neither https nor a local http address"),
    }
    reqwest::Url::parse(&format!("{}{path}", server.trim_end_matches('/')))
        .map_err(|_| "the server address is not a URL")
}

fn failure(error: &reqwest::Error) -> String {
    (if error.is_timeout() {
        REQUEST_TIMED_OUT
    } else if error.is_connect() {
        NOT_CONNECTED
    } else {
        REQUEST_FAILED
    })
    .to_owned()
}

fn read_body(mut response: reqwest::blocking::Response, limit: u64, deadline: Instant) -> Result<String, String> {
    let mut bytes = Vec::new();
    let mut chunk = [0u8; 4096];
    loop {
        if Instant::now() >= deadline {
            return Err(REPLY_TIMED_OUT.to_owned());
        }
        match response.read(&mut chunk) {
            Ok(0) => break,
            Ok(n) => bytes.extend_from_slice(&chunk[..n]),
            Err(_) => return Err(REPLY_CUT.to_owned()),
        }
        if bytes.len() as u64 > limit {
            return Err("the reply is too large".to_owned());
        }
    }
    String::from_utf8(bytes).map_err(|_| "the reply is not text".to_owned())
}

fn exchange(url: reqwest::Url, body: String, timeout: Duration, limit: u64) -> Result<(u16, String), String> {
    let deadline = Instant::now() + timeout;
    let mut builder = reqwest::blocking::Client::builder().redirect(reqwest::redirect::Policy::none()).timeout(timeout);
    if url.scheme() == "http" {
        builder = builder.no_proxy();
    }
    let client = builder.build().map_err(|_| "the HTTP client could not be built".to_owned())?;
    let response = client
        .post(url)
        .header(reqwest::header::CONTENT_TYPE, "application/json")
        .body(body)
        .send()
        .map_err(|e| failure(&e))?;
    let status = response.status();
    let body = read_body(response, limit, deadline)?;
    Ok((status.as_u16(), body))
}

fn check_with<F>(store: &Store, keys: &[VerifyingKey], server: &str, take: bool, timeout: Duration, ask: F) -> Outcome
where
    F: FnOnce(reqwest::Url, String) -> Result<(u16, String), String> + Send + 'static,
{
    if store.licence(keys).is_none() {
        return Outcome::NotAccepted;
    }
    let (device, _lock) = match begin(store, timeout) {
        Ok(begun) => begun,
        Err(outcome) => return outcome,
    };
    let Some((licence, text)) = store.licence_text(keys) else { return Outcome::NotAccepted };
    let (state, receipt) = match ask_server(&device, keys, (&licence, &text), server, take, timeout, ask) {
        Ok(answer) => answer,
        Err(outcome) => return outcome,
    };
    if store.licence_text(keys).is_none_or(|(_, now)| now != text) {
        return unreachable("the licence changed meanwhile");
    }
    settled(state, store.save_receipt(&receipt))
}

/// Runs `ask` on a thread of its own: no answer holds the caller longer than `timeout`.
fn post<F>(
    server: &str,
    path: &str,
    request: &serde_json::Value,
    timeout: Duration,
    ask: F,
) -> Result<(u16, String), String>
where
    F: FnOnce(reqwest::Url, String) -> Result<(u16, String), String> + Send + 'static,
{
    use std::sync::mpsc::{RecvTimeoutError, channel};
    let url = endpoint(server, path)?;
    let (sender, receiver) = channel();
    let body = request.to_string();
    std::thread::spawn(move || drop(sender.send(ask(url, body))));
    receiver.recv_timeout(timeout).unwrap_or_else(|e| {
        Err(match e {
            RecvTimeoutError::Timeout => NO_ANSWER,
            RecvTimeoutError::Disconnected => "the exchange with the server failed",
        }
        .to_owned())
    })
}

fn field(body: &str, name: &str) -> Option<String> {
    serde_json::from_str::<serde_json::Value>(body).ok()?.get(name)?.as_str().map(str::to_owned)
}

fn error_code(body: &str) -> Option<String> {
    field(body, "error")
}

/// The server's receipt for `licence` on this computer: what it says and its signed text. Saves nothing.
fn ask_server<F>(
    device: &str,
    keys: &[VerifyingKey],
    (licence, text): (&Licence, &str),
    server: &str,
    take: bool,
    timeout: Duration,
    ask: F,
) -> Result<(State, String), Outcome>
where
    F: FnOnce(reqwest::Url, String) -> Result<(u16, String), String> + Send + 'static,
{
    let request = serde_json::json!({
        "v": 1,
        "licence": text,
        "device": device,
        "take": take,
        "app": env!("CARGO_PKG_VERSION"),
    });
    let (status, body) = post(server, "/v1/check", &request, timeout, ask).map_err(Outcome::Unreachable)?;
    match status {
        200 => {}
        400 if error_code(&body).as_deref() == Some("not_a_licence") => return Err(Outcome::NotAccepted),
        400 => return Err(unreachable("the server refused the request")),
        _ => return Err(Outcome::Unreachable(format!("the server answered {status}"))),
    }
    let receipt = open::<Receipt>(&body, keys).map_err(|_| unreachable("the reply is not a signed receipt"))?;
    if receipt.licence != licence.id || receipt.device != device {
        return Err(unreachable("the receipt is for another licence or device"));
    }
    Ok((receipt.state, body))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Mode, seal};
    use ed25519_dalek::SigningKey;
    use std::io::Write;
    use std::net::TcpListener;
    use std::time::Instant;

    fn fixture() -> (tempfile::TempDir, Store, SigningKey) {
        let dir = tempfile::tempdir().unwrap();
        let mut seed = [0u8; 32];
        getrandom::fill(&mut seed).unwrap();
        let key = SigningKey::from_bytes(&seed);
        let store = Store::new(&dir.path().join("data"), &dir.path().join("config"));
        let licence = Licence { v: 1, id: "lic-1".into(), number: 7, name: "Ada".into(), issued: "2026-12-16".into() };
        store.save_licence(&seal(&licence, &key)).unwrap();
        let receipt = Receipt {
            v: 1,
            licence: "lic-1".into(),
            device: store.device().unwrap(),
            state: State::Active,
            at: "now".into(),
        };
        store.save_receipt(&seal(&receipt, &key)).unwrap();
        store.set_commercial(true).unwrap();
        (dir, store, key)
    }

    fn keep_commercial(store: &Store, key: &SigningKey, server: &str, timeout: Duration, limit: u64) {
        let keys = [key.verifying_key()];
        let started = Instant::now();
        let outcome =
            check_with(store, &keys, server, true, timeout, move |url, body| exchange(url, body, timeout, limit));
        assert!(matches!(outcome, Outcome::Unreachable(_)), "{outcome:?}");
        assert!(started.elapsed() < Duration::from_secs(3), "took {:?}", started.elapsed());
        assert_eq!(store.mode(&keys), Mode::Commercial { number: 7 });
    }

    #[test]
    fn no_answer_ends_at_the_limit() {
        let (_dir, store, key) = fixture();
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let server = format!("http://{}", listener.local_addr().unwrap());
        let _held = std::thread::spawn(move || {
            let _conn = listener.accept();
            std::thread::sleep(Duration::from_secs(10));
        });
        keep_commercial(&store, &key, &server, Duration::from_millis(300), MAX_BODY);
    }

    #[test]
    fn a_dripping_body_ends_at_the_limit() {
        let (_dir, store, key) = fixture();
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let server = format!("http://{}", listener.local_addr().unwrap());
        let _drip = std::thread::spawn(move || {
            let (mut conn, _) = listener.accept().unwrap();
            let mut buf = [0u8; 4096];
            let _ = conn.read(&mut buf);
            let _ = conn.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n");
            for _ in 0..100 {
                if conn.write_all(b"x").is_err() {
                    break;
                }
                std::thread::sleep(Duration::from_millis(100));
            }
        });
        keep_commercial(&store, &key, &server, Duration::from_millis(500), MAX_BODY);
    }

    #[test]
    fn a_stalled_body_ends_at_the_limit() {
        let (_dir, store, key) = fixture();
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let server = format!("http://{}", listener.local_addr().unwrap());
        let _stall = std::thread::spawn(move || {
            let (mut conn, _) = listener.accept().unwrap();
            let mut buf = [0u8; 4096];
            let _ = conn.read(&mut buf);
            let _ = conn.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\nx");
            std::thread::sleep(Duration::from_secs(10));
        });
        keep_commercial(&store, &key, &server, Duration::from_millis(500), MAX_BODY);
    }

    #[test]
    fn a_small_limit_refuses_a_long_reply() {
        let (_dir, store, key) = fixture();
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let server = format!("http://{}", listener.local_addr().unwrap());
        let _reply = std::thread::spawn(move || {
            let (mut conn, _) = listener.accept().unwrap();
            let mut buf = [0u8; 4096];
            let _ = conn.read(&mut buf);
            let _ = conn.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n");
            let _ = conn.write_all(&[b'x'; 100]);
        });
        keep_commercial(&store, &key, &server, Duration::from_secs(2), 50);
    }

    fn snapshot(dir: &std::path::Path) -> Vec<(std::path::PathBuf, Vec<u8>)> {
        let mut out = Vec::new();
        let mut todo = vec![dir.to_path_buf()];
        while let Some(d) = todo.pop() {
            for entry in std::fs::read_dir(d).unwrap().flatten() {
                let path = entry.path();
                if path.is_dir() { todo.push(path) } else { out.push((path.clone(), std::fs::read(&path).unwrap())) }
            }
        }
        out.sort();
        out
    }

    fn moved(store: &Store, key: &SigningKey) -> String {
        let receipt = Receipt {
            v: 1,
            licence: "lic-1".into(),
            device: store.device().unwrap(),
            state: State::Moved,
            at: "now".into(),
        };
        seal(&receipt, key)
    }

    #[test]
    fn headers_late_then_silence_stay_near_the_limit() {
        let (_dir, store, key) = fixture();
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let server = format!("http://{}", listener.local_addr().unwrap());
        let _slow = std::thread::spawn(move || {
            let (mut conn, _) = listener.accept().unwrap();
            let mut buf = [0u8; 4096];
            let _ = conn.read(&mut buf);
            std::thread::sleep(Duration::from_millis(900));
            let _ = conn.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\nx");
            std::thread::sleep(Duration::from_secs(10));
        });
        let keys = [key.verifying_key()];
        let started = Instant::now();
        let limit = Duration::from_millis(1000);
        let outcome = check_with(&store, &keys, &server, true, limit, move |u, b| exchange(u, b, limit, MAX_BODY));
        assert!(matches!(outcome, Outcome::Unreachable(_)));
        assert!(started.elapsed() < Duration::from_millis(1400), "took {:?}", started.elapsed());
    }

    #[test]
    fn a_hung_exchange_does_not_hold_the_caller_or_write_later() {
        let (dir, store, key) = fixture();
        let keys = [key.verifying_key()];
        let before = snapshot(dir.path());
        let late = moved(&store, &key);
        let started = Instant::now();
        let outcome = check_with(&store, &keys, "http://127.0.0.1:1", true, Duration::from_millis(300), move |_, _| {
            std::thread::sleep(Duration::from_millis(900));
            Ok((200, late))
        });
        assert!(matches!(outcome, Outcome::Unreachable(_)));
        assert!(started.elapsed() < Duration::from_millis(700), "took {:?}", started.elapsed());
        std::thread::sleep(Duration::from_millis(1200));
        assert_eq!(snapshot(dir.path()), before);
        assert_eq!(store.mode(&keys), Mode::Commercial { number: 7 });
    }

    #[test]
    fn a_licence_replaced_meanwhile_saves_nothing() {
        let (dir, store, key) = fixture();
        let keys = [key.verifying_key()];
        let (data, config) = (dir.path().join("data"), dir.path().join("config"));
        let reply = moved(&store, &key);
        let other_key = key.clone();
        let swap = move |_, _| {
            let other =
                Licence { v: 1, id: "lic-2".into(), number: 8, name: "Eve".into(), issued: "2026-12-17".into() };
            Store::new(&data, &config).save_licence(&seal(&other, &other_key)).unwrap();
            Ok((200, reply))
        };
        let before = snapshot(dir.path());
        let outcome = check_with(&store, &keys, "http://127.0.0.1:1", true, Duration::from_secs(5), swap);
        assert_eq!(outcome, Outcome::Unreachable("the licence changed meanwhile".into()));
        let after = snapshot(dir.path());
        let receipts = |s: &[(std::path::PathBuf, Vec<u8>)]| {
            s.iter().filter(|(p, _)| p.ends_with("receipt")).cloned().collect::<Vec<_>>()
        };
        assert_eq!(receipts(&after), receipts(&before));
    }

    /// Answers one request with `body`.
    fn once(body: String) -> String {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let server = format!("http://{}", listener.local_addr().unwrap());
        std::thread::spawn(move || {
            let (mut conn, _) = listener.accept().unwrap();
            let _ = conn.read(&mut [0u8; 8192]);
            let _ = write!(conn, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{body}", body.len());
        });
        server
    }

    #[test]
    fn an_older_answer_does_not_replace_a_newer_one() {
        let (dir, store, key) = fixture();
        let keys = [key.verifying_key()];
        let (text, active) = ["licence", "receipt"]
            .map(|name| std::fs::read_to_string(dir.path().join("data/licence").join(name)).unwrap())
            .into();
        let late = moved(&store, &key);
        let (asked, wait) = std::sync::mpsc::channel();
        let ask = move |_, _| {
            asked.send(()).unwrap();
            std::thread::sleep(Duration::from_millis(500));
            Ok((200, late))
        };
        std::thread::scope(|s| {
            let check = s.spawn(|| check_with(&store, &keys, "http://127.0.0.1:1", false, Duration::from_secs(5), ask));
            wait.recv().unwrap();
            assert_eq!(take(&store, &keys, &once(active), &text), Outcome::Active);
            assert_eq!(check.join().unwrap(), Outcome::Moved);
        });
        assert_eq!(store.mode(&keys), Mode::Commercial { number: 7 });
    }

    #[test]
    fn only_a_failed_connection_is_offline() {
        let (_dir, store, key) = fixture();
        let keys = [key.verifying_key()];
        let limit = Duration::from_millis(300);
        let asked = |server: &str, ask: Box<dyn FnOnce() -> Result<(u16, String), String> + Send>| {
            check_with(&store, &keys, server, false, limit, move |_, _| ask())
        };
        let local = "http://127.0.0.1:1";
        let slow = || {
            std::thread::sleep(Duration::from_millis(900));
            Err(String::new())
        };
        assert!(asked(local, Box::new(slow)).offline());
        assert!(check(&store, &keys, local, false).offline());
        assert!(!asked(local, Box::new(|| Ok((500, String::new())))).offline());
        assert!(!asked(local, Box::new(|| Ok((200, "<html>".into())))).offline());
        assert!(!asked("ftp://x", Box::new(|| panic!("asked"))).offline());
        assert!(!Outcome::Moved.offline());
        let _held = store.lock(limit).unwrap();
        assert!(!asked(local, Box::new(|| panic!("asked"))).offline());
    }

    #[test]
    fn a_held_lock_ends_at_the_limit() {
        let (dir, store, key) = fixture();
        let held = std::fs::File::open(dir.path().join("config/licence-device.lock")).unwrap();
        held.lock().unwrap();
        let started = Instant::now();
        let ask = |_, _| panic!("asked");
        let limit = Duration::from_millis(300);
        let outcome = check_with(&store, &[key.verifying_key()], "http://127.0.0.1:1", false, limit, ask);
        assert_eq!(outcome, Outcome::Unreachable("another Mimvox program is asking the server".into()));
        assert!(started.elapsed() < Duration::from_secs(2), "took {:?}", started.elapsed());
    }

    #[test]
    fn plain_http_is_for_loopback_only() {
        for ok in
            ["http://localhost:1", "http://127.0.0.1:1", "http://[::1]:1", "https://hevlich.com/x", "http://127.1.2.3"]
        {
            assert!(endpoint(ok, "/v1/check").is_ok(), "{ok}");
        }
        for bad in [
            "http://hevlich.com",
            "http://192.0.2.1",
            "http://localhost.example.com",
            "ftp://127.0.0.1",
            "127.0.0.1",
            "",
        ] {
            assert!(endpoint(bad, "/v1/check").is_err(), "{bad}");
        }
        let check = endpoint("https://hevlich.com/mimvox/licence/", "/v1/check").unwrap();
        assert_eq!(check.path(), "/mimvox/licence/v1/check");
    }

    #[cfg(not(feature = "licence-dev"))]
    #[test]
    fn the_server_is_fixed_without_the_dev_feature() {
        assert_eq!(server(), SERVER);
    }

    #[cfg(feature = "licence-dev")]
    #[test]
    fn the_dev_feature_reads_the_environment() {
        unsafe { std::env::set_var("MIMVOX_LICENCE_SERVER", "http://127.0.0.1:9") };
        assert_eq!(server(), "http://127.0.0.1:9");
        unsafe { std::env::remove_var("MIMVOX_LICENCE_SERVER") };
        assert_eq!(server(), SERVER);
    }
}
