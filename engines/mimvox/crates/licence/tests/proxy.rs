#![cfg(feature = "client")]

use mimvox_licence::{Licence, Outcome, Receipt, State, Store, check, seal};
use std::io::{Read, Write};
use std::net::TcpListener;

#[test]
fn a_loopback_server_is_not_asked_through_the_proxy() {
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    let key = ed25519_dalek::SigningKey::from_bytes(&seed);
    let dir = tempfile::tempdir().unwrap();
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
    let reply = seal(&receipt, &key);

    let proxy = TcpListener::bind("127.0.0.1:0").unwrap();
    let proxy_address = proxy.local_addr().unwrap();
    std::thread::spawn(move || drop(proxy.accept()));
    let server = TcpListener::bind("127.0.0.1:0").unwrap();
    let address = server.local_addr().unwrap();
    std::thread::spawn(move || {
        let (mut conn, _) = server.accept().unwrap();
        let mut buf = [0u8; 8192];
        let _ = conn.read(&mut buf);
        let head = format!("HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", reply.len());
        let _ = conn.write_all(head.as_bytes());
        let _ = conn.write_all(reply.as_bytes());
    });

    // One test in this binary, so no other test sees the changed environment.
    unsafe {
        std::env::set_var("HTTP_PROXY", format!("http://{proxy_address}"));
        std::env::set_var("http_proxy", format!("http://{proxy_address}"));
    }
    let outcome = check(&store, &[key.verifying_key()], &format!("http://{address}"), true);
    assert_eq!(outcome, Outcome::Active);
}
