#![cfg(feature = "client")]

use axum::http::{StatusCode, header};
use axum::routing::post;
use axum::{Json, Router};
use ed25519_dalek::{SigningKey, VerifyingKey};
use mimvox_licence::{
    Licence, Mode, NoNumber, Outcome, Receipt, SignIn, State, Store, apple_number, check, enter_code, request_code,
    seal, take_free,
};
use serde_json::{Value, json};
use std::sync::{Arc, Mutex};

fn serve(router: Router) -> String {
    let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    listener.set_nonblocking(true).unwrap();
    let server = format!("http://{}", listener.local_addr().unwrap());
    std::thread::spawn(move || {
        tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap().block_on(async move {
            axum::serve(tokio::net::TcpListener::from_std(listener).unwrap(), router).await.unwrap();
        });
    });
    server
}

type Asked = Arc<Mutex<Vec<Value>>>;

fn fixed(path: &str, status: StatusCode, body: String) -> (String, Asked) {
    let asked = Asked::default();
    let seen = asked.clone();
    let answer = move |Json(request): Json<Value>| async move {
        seen.lock().unwrap().push(request);
        (status, [(header::CONTENT_TYPE, "application/json")], body)
    };
    (serve(Router::new().route(path, post(answer))), asked)
}

fn key(seed: u8) -> SigningKey {
    SigningKey::from_bytes(&[seed; 32])
}

fn licence(id: &str, number: u32) -> Licence {
    Licence { v: 1, id: id.into(), number, name: "App Store buyer".into(), issued: "2026-12-16".into() }
}

#[test]
fn a_purchase_gets_its_number() {
    let sealed = seal(&licence("a", 7), &key(1));
    let (server, asked) = fixed("/v1/apple", StatusCode::OK, json!({ "licence": sealed }).to_string());
    let keys = [key(1).verifying_key()];
    let got = apple_number(&keys, &server, "jws", None).unwrap();
    assert_eq!((got.0.number, &got.1), (7, &sealed));
    apple_number(&keys, &server, "jws", Some(&sealed)).unwrap();
    assert_eq!(
        *asked.lock().unwrap(),
        [json!({"transaction": "jws", "licence": null}), json!({"transaction": "jws", "licence": sealed})]
    );
}

#[test]
fn every_other_answer_is_no_number() {
    let keys = [key(1).verifying_key()];
    let asked = |status, body: &str| {
        apple_number(&keys, &fixed("/v1/apple", status, body.to_owned()).0, "jws", None).map(|got| got.0.number)
    };
    assert_eq!(asked(StatusCode::CONFLICT, r#"{"error":"test_purchase"}"#), Err(NoNumber::TestPurchase));
    assert_eq!(asked(StatusCode::GONE, r#"{"error":"refunded"}"#), Err(NoNumber::Refused));
    assert_eq!(asked(StatusCode::BAD_REQUEST, r#"{"error":"not_accepted"}"#), Err(NoNumber::Refused));
    let forged = json!({ "licence": seal(&licence("a", 7), &key(2)) }).to_string();
    for (status, body) in [
        (StatusCode::OK, forged.as_str()),
        (StatusCode::OK, "<html>log in</html>"),
        (StatusCode::INTERNAL_SERVER_ERROR, ""),
        (StatusCode::CONFLICT, "<html>"),
        (StatusCode::GONE, "<html>"),
    ] {
        assert!(matches!(asked(status, body), Err(NoNumber::Unreachable(_))), "{status} {body}");
    }
    assert!(matches!(apple_number(&keys, "http://127.0.0.1:9", "jws", None), Err(NoNumber::Unreachable(_))));
}

#[test]
fn a_code_is_asked_for_and_entered() {
    let (server, asked) = fixed("/v1/signin", StatusCode::ACCEPTED, String::new());
    assert_eq!(request_code(&server, "ada@example.com"), Ok(()));
    assert_eq!(*asked.lock().unwrap(), [json!({"email": "ada@example.com"})]);
    assert!(request_code(&fixed("/v1/signin", StatusCode::TOO_MANY_REQUESTS, String::new()).0, "a@b.c").is_err());

    let entered = |status, body: &str| {
        let (server, asked) = fixed("/v1/signin/code", status, body.to_owned());
        let said = enter_code(&server, "ada@example.com", "012345");
        assert_eq!(*asked.lock().unwrap(), [json!({"email": "ada@example.com", "code": "012345"})]);
        said
    };
    assert_eq!(entered(StatusCode::OK, r#"{"licences":["x","y"]}"#), SignIn::Licences(vec!["x".into(), "y".into()]));
    assert_eq!(entered(StatusCode::FORBIDDEN, r#"{"error":"wrong_code"}"#), SignIn::WrongCode);
    for (status, body) in [
        (StatusCode::FORBIDDEN, "<html>"),
        (StatusCode::OK, "<html>"),
        (StatusCode::TOO_MANY_REQUESTS, ""),
        (StatusCode::INTERNAL_SERVER_ERROR, ""),
    ] {
        assert!(matches!(entered(status, body), SignIn::Unreachable(_)), "{status} {body}");
    }
}

/// Licences in `elsewhere` are in use on another computer until this one takes them.
fn licence_server(key: SigningKey, elsewhere: &'static [&'static str]) -> String {
    let taken = Arc::new(Mutex::new(Vec::<String>::new()));
    let keys = [key.verifying_key()];
    let answer = move |Json(asked): Json<Value>| async move {
        let text = asked["licence"].as_str().unwrap();
        let id = mimvox_licence::open::<Licence>(text, &keys).unwrap().id;
        let mut taken = taken.lock().unwrap();
        if asked["take"] == true {
            taken.push(id.clone());
        }
        let moved = elsewhere.contains(&id.as_str()) && !taken.contains(&id);
        let state = if moved { State::Moved } else { State::Active };
        let device = asked["device"].as_str().unwrap().to_owned();
        seal(&Receipt { v: 1, licence: id, device, state, at: "now".into() }, &key)
    };
    serve(Router::new().route("/v1/check", post(answer)))
}

fn store() -> (tempfile::TempDir, Store, Vec<VerifyingKey>) {
    let dir = tempfile::tempdir().unwrap();
    let store = Store::new(&dir.path().join("data"), &dir.path().join("config"));
    store.set_commercial(true).unwrap();
    (dir, store, vec![key(1).verifying_key()])
}

#[test]
fn the_newest_licence_not_used_elsewhere_is_taken() {
    let texts = [("new", 3), ("mid", 2), ("old", 1)].map(|(id, n)| seal(&licence(id, n), &key(1)));
    let (_dir, store, keys) = store();
    assert_eq!(take_free(&store, &keys, &licence_server(key(1), &["new"]), &texts), Outcome::Active);
    assert_eq!(store.mode(&keys), Mode::Commercial { number: 2 });
}

#[test]
fn a_licence_used_elsewhere_waits_for_the_buyers_word() {
    let texts = [("new", 3), ("old", 1)].map(|(id, n)| seal(&licence(id, n), &key(1)));
    let (_dir, store, keys) = store();
    let server = licence_server(key(1), &["new", "old"]);
    assert_eq!(take_free(&store, &keys, &server, &texts), Outcome::Moved);
    assert_eq!((store.mode(&keys), store.licence(&keys).unwrap().number), (Mode::Personal, 3));
    assert_eq!(check(&store, &keys, &server, true), Outcome::Active);
    assert_eq!(store.mode(&keys), Mode::Commercial { number: 3 });
}

#[test]
fn no_usable_licence_saves_nothing() {
    let (_dir, store, keys) = store();
    let forged = seal(&licence("a", 1), &key(2));
    assert_eq!(take_free(&store, &keys, "http://127.0.0.1:9", &[]), Outcome::NotAccepted);
    assert_eq!(take_free(&store, &keys, "http://127.0.0.1:9", &[forged]), Outcome::NotAccepted);
    let good = seal(&licence("a", 1), &key(1));
    assert!(matches!(take_free(&store, &keys, "http://127.0.0.1:9", &[good]), Outcome::Unreachable(_)));
    assert!(store.licence(&keys).is_none());
}
