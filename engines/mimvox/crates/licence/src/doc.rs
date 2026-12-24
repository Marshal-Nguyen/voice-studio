use base64::{Engine, engine::general_purpose::STANDARD};
use ed25519_dalek::{Signature, VerifyingKey};
use serde::{Deserialize, Serialize, de::DeserializeOwned};

pub const MAX_NUMBER: u32 = 1_048_575;

/// In the sound of an App Store purchase until its own number arrives; the server never gives it to anybody.
pub const APP_STORE_NUMBER: u32 = MAX_NUMBER;

pub static PUBLIC_KEYS: &[[u8; 32]] = &[[
    75, 235, 227, 7, 72, 88, 42, 95, 83, 71, 243, 84, 215, 42, 166, 96, 245, 49, 58, 149, 155, 33, 229, 97, 71, 93, 86,
    14, 3, 230, 25, 71,
]];

const FILE_VERSION: u64 = 1;

#[cfg(feature = "licence-dev")]
const DEV_SEED: [u8; 32] = *b"mimvox-licence-DEVELOPMENT-SEED!";

/// The key behind the one public key that `licence-dev` adds; its seed is public, so it proves nothing.
#[cfg(feature = "licence-dev")]
pub fn dev_signing_key() -> ed25519_dalek::SigningKey {
    ed25519_dalek::SigningKey::from_bytes(&DEV_SEED)
}

pub fn keys() -> Vec<VerifyingKey> {
    let keys = PUBLIC_KEYS.iter().filter_map(|k| VerifyingKey::from_bytes(k).ok());
    #[cfg(feature = "licence-dev")]
    let keys = keys.chain([dev_signing_key().verifying_key()]);
    keys.collect()
}

pub fn available() -> bool {
    !keys().is_empty()
}

pub fn label(number: u32) -> String {
    format!("MVX-{number:07}")
}

/// The file is JSON; its own ending lets a double click open it in the app.
pub const EXTENSION: &str = "mvxlic";

pub fn file_name(number: u32) -> String {
    format!("mimvox-licence-{}.{EXTENSION}", label(number))
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Licence {
    pub v: u8,
    pub id: String,
    pub number: u32,
    pub name: String,
    pub issued: String,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum State {
    Active,
    Moved,
    Revoked,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Receipt {
    pub v: u8,
    pub licence: String,
    pub device: String,
    pub state: State,
    pub at: String,
}

pub trait Doc: Serialize + DeserializeOwned {
    const CONTEXT: &'static [u8];

    fn valid(&self) -> bool {
        true
    }
}

impl Doc for Licence {
    const CONTEXT: &'static [u8] = b"mimvox-licence-v1\0";

    fn valid(&self) -> bool {
        (1..=MAX_NUMBER).contains(&self.number)
    }
}

impl Doc for Receipt {
    const CONTEXT: &'static [u8] = b"mimvox-receipt-v1\0";
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refused {
    NotALicence,
    BadSignature,
    TooNew,
}

#[derive(Serialize, Deserialize)]
struct Envelope {
    mimvox_licence: u64,
    payload: String,
    signature: String,
}

fn signed_bytes<T: Doc>(payload: &[u8]) -> Vec<u8> {
    [T::CONTEXT, payload].concat()
}

pub fn open<T: Doc>(text: &str, keys: &[VerifyingKey]) -> Result<T, Refused> {
    let text = text.trim_start_matches('\u{feff}').trim();
    let value: serde_json::Value = serde_json::from_str(text).map_err(|_| Refused::NotALicence)?;
    match value.get("mimvox_licence").and_then(|v| v.as_u64()) {
        Some(v) if v > FILE_VERSION => return Err(Refused::TooNew),
        Some(FILE_VERSION) => {}
        _ => return Err(Refused::NotALicence),
    }
    let envelope: Envelope = serde_json::from_value(value).map_err(|_| Refused::NotALicence)?;
    let payload = STANDARD.decode(envelope.payload.trim()).map_err(|_| Refused::NotALicence)?;
    let signature = STANDARD.decode(envelope.signature.trim()).map_err(|_| Refused::NotALicence)?;
    let signature = Signature::from_slice(&signature).map_err(|_| Refused::NotALicence)?;

    let signed = signed_bytes::<T>(&payload);
    if !keys.iter().any(|k| k.verify_strict(&signed, &signature).is_ok()) {
        return Err(Refused::BadSignature);
    }

    let value: serde_json::Value = serde_json::from_slice(&payload).map_err(|_| Refused::NotALicence)?;
    match value.get("v").and_then(|v| v.as_u64()) {
        Some(v) if v > FILE_VERSION => return Err(Refused::TooNew),
        Some(FILE_VERSION) => {}
        _ => return Err(Refused::NotALicence),
    }
    let doc: T = serde_json::from_value(value).map_err(|_| Refused::NotALicence)?;
    doc.valid().then_some(doc).ok_or(Refused::NotALicence)
}

#[cfg(feature = "sign")]
pub fn seal<T: Doc>(doc: &T, key: &ed25519_dalek::SigningKey) -> String {
    use ed25519_dalek::Signer;
    let payload = serde_json::to_vec(doc).expect("a licence document is always serialisable");
    let signature = key.sign(&signed_bytes::<T>(&payload));
    let envelope = Envelope {
        mimvox_licence: FILE_VERSION,
        payload: STANDARD.encode(&payload),
        signature: STANDARD.encode(signature.to_bytes()),
    };
    serde_json::to_string_pretty(&envelope).expect("an envelope is always serialisable")
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::SigningKey;

    fn key() -> SigningKey {
        let mut seed = [0u8; 32];
        getrandom::fill(&mut seed).unwrap();
        SigningKey::from_bytes(&seed)
    }

    fn licence() -> Licence {
        Licence {
            v: 1,
            id: "0f8fad5b-d9cb-469f-a165-70867728950e".into(),
            number: 427193,
            name: "Ada Lovelace".into(),
            issued: "2026-12-16".into(),
        }
    }

    fn receipt(state: State) -> Receipt {
        Receipt { v: 1, licence: licence().id, device: "a".repeat(32), state, at: "2026-12-16T10:00:00Z".into() }
    }

    #[test]
    fn a_sealed_licence_opens() {
        let k = key();
        let text = seal(&licence(), &k);
        assert_eq!(open::<Licence>(&text, &[k.verifying_key()]), Ok(licence()));
    }

    #[test]
    fn a_sealed_receipt_opens() {
        let k = key();
        let text = seal(&receipt(State::Moved), &k);
        assert_eq!(open::<Receipt>(&text, &[k.verifying_key()]), Ok(receipt(State::Moved)));
    }

    #[test]
    fn one_changed_byte_is_refused() {
        let k = key();
        let text = seal(&licence(), &k);
        let at = text.find("\"signature\"").unwrap() + 15;
        let mut bytes = text.into_bytes();
        bytes[at] = if bytes[at] == b'A' { b'B' } else { b'A' };
        let text = String::from_utf8(bytes).unwrap();
        assert_eq!(open::<Licence>(&text, &[k.verifying_key()]), Err(Refused::BadSignature));
    }

    #[test]
    fn a_changed_payload_is_refused() {
        let k = key();
        let other = Licence { name: "Eve".into(), ..licence() };
        let forged = seal(&other, &k);
        let real = seal(&licence(), &k);
        let payload = |t: &str| {
            let v: serde_json::Value = serde_json::from_str(t).unwrap();
            v["payload"].as_str().unwrap().to_owned()
        };
        let text = real.replace(&payload(&real), &payload(&forged));
        assert_eq!(open::<Licence>(&text, &[k.verifying_key()]), Err(Refused::BadSignature));
    }

    #[test]
    fn a_receipt_is_not_a_licence() {
        let k = key();
        let text = seal(&receipt(State::Active), &k);
        let keys = [k.verifying_key()];
        assert_eq!(open::<Licence>(&text, &keys), Err(Refused::BadSignature));
        let text = seal(&licence(), &k);
        assert_eq!(open::<Receipt>(&text, &keys), Err(Refused::BadSignature));
    }

    #[test]
    fn another_key_is_refused() {
        let text = seal(&licence(), &key());
        assert_eq!(open::<Licence>(&text, &[key().verifying_key()]), Err(Refused::BadSignature));
        assert_eq!(open::<Licence>(&text, &[]), Err(Refused::BadSignature));
    }

    #[test]
    fn a_second_key_opens_old_files() {
        let (old, new) = (key(), key());
        let text = seal(&licence(), &old);
        let keys = [new.verifying_key(), old.verifying_key()];
        assert_eq!(open::<Licence>(&text, &keys), Ok(licence()));
    }

    #[test]
    fn a_bom_crlf_and_spaces_around_do_not_matter() {
        let k = key();
        let text = seal(&licence(), &k).replace('\n', "\r\n");
        let wrapped = format!("\u{feff}  \r\n{text}\r\n  ");
        assert_eq!(open::<Licence>(&wrapped, &[k.verifying_key()]), Ok(licence()));
    }

    #[test]
    fn an_html_page_is_not_a_licence() {
        let keys = [key().verifying_key()];
        for text in ["<!DOCTYPE html><html></html>", "", "{}", "[]", "null", "{\"mimvox_licence\": \"1\"}"] {
            assert_eq!(open::<Licence>(text, &keys), Err(Refused::NotALicence), "{text}");
        }
    }

    #[test]
    fn number_0_and_1048576_are_refused() {
        let k = key();
        for number in [0, MAX_NUMBER + 1, u32::MAX] {
            let text = seal(&Licence { number, ..licence() }, &k);
            assert_eq!(open::<Licence>(&text, &[k.verifying_key()]), Err(Refused::NotALicence));
        }
        for number in [1, MAX_NUMBER] {
            let text = seal(&Licence { number, ..licence() }, &k);
            assert!(open::<Licence>(&text, &[k.verifying_key()]).is_ok());
        }
    }

    #[test]
    fn a_newer_file_or_payload_is_too_new() {
        let k = key();
        let keys = [k.verifying_key()];
        let text = seal(&licence(), &k).replace("\"mimvox_licence\": 1", "\"mimvox_licence\": 2");
        assert_eq!(open::<Licence>(&text, &keys), Err(Refused::TooNew));
        let text = seal(&Licence { v: 2, ..licence() }, &k);
        assert_eq!(open::<Licence>(&text, &keys), Err(Refused::TooNew));
    }

    #[test]
    fn a_newer_payload_with_a_bad_signature_is_not_too_new() {
        let text = seal(&Licence { v: 2, ..licence() }, &key());
        assert_eq!(open::<Licence>(&text, &[key().verifying_key()]), Err(Refused::BadSignature));
    }

    #[test]
    fn unknown_payload_fields_are_ignored() {
        use base64::{Engine, engine::general_purpose::STANDARD};
        let k = key();
        let payload = br#"{"v":1,"id":"x","number":5,"name":"n","issued":"d","extra":[1,2]}"#;
        let mut signed = Licence::CONTEXT.to_vec();
        signed.extend_from_slice(payload);
        let sig = ed25519_dalek::Signer::sign(&k, &signed);
        let text = format!(
            "{{\"mimvox_licence\":1,\"payload\":\"{}\",\"signature\":\"{}\"}}",
            STANDARD.encode(payload),
            STANDARD.encode(sig.to_bytes())
        );
        assert_eq!(open::<Licence>(&text, &[k.verifying_key()]).unwrap().number, 5);
    }

    #[test]
    fn a_label_has_seven_digits() {
        assert_eq!(label(427193), "MVX-0427193");
        assert_eq!(label(7), "MVX-0000007");
    }

    #[test]
    fn without_any_key_nothing_opens() {
        let text = seal(&licence(), &key());
        assert_eq!(open::<Licence>(&text, &[]), Err(Refused::BadSignature));
    }

    #[test]
    fn every_public_key_parses_and_is_not_weak() {
        for bytes in PUBLIC_KEYS {
            assert!(!VerifyingKey::from_bytes(bytes).expect("a public key that does not parse").is_weak());
        }
        assert_eq!(keys().len(), PUBLIC_KEYS.len() + usize::from(cfg!(feature = "licence-dev")));
    }

    #[cfg(not(feature = "licence-dev"))]
    #[test]
    fn without_the_dev_feature_a_test_key_is_not_accepted() {
        assert_eq!(available(), !PUBLIC_KEYS.is_empty());
        let text = seal(&licence(), &key());
        assert_eq!(open::<Licence>(&text, &keys()), Err(Refused::BadSignature));
    }

    #[cfg(feature = "licence-dev")]
    #[test]
    fn the_dev_feature_adds_one_test_key() {
        assert!(keys().contains(&dev_signing_key().verifying_key()));
        assert!(available());
        let text = seal(&licence(), &dev_signing_key());
        assert_eq!(open::<Licence>(&text, &keys()), Ok(licence()));
        assert_eq!(open::<Licence>(&seal(&licence(), &key()), &keys()), Err(Refused::BadSignature));
    }

    const DEV_SEED_LITERAL: &[u8; 32] = b"mimvox-licence-DEVELOPMENT-SEED!";

    const LITERAL_LICENCE: &str = r#"{
  "mimvox_licence": 1,
  "payload": "eyJ2IjoxLCJpZCI6IjBmOGZhZDViLWQ5Y2ItNDY5Zi1hMTY1LTcwODY3NzI4OTUwZSIsIm51bWJlciI6NDI3MTkzLCJuYW1lIjoiQWRhIExvdmVsYWNlIiwiaXNzdWVkIjoiMjAyNi0xMi0xNiJ9",
  "signature": "d2UvrJfpaBCg7zbDJFpe+EABE/xE75GWWFqWaxZ/H35XOohnYaB0G2wpa6Ti8ctQPixPwbQHry1fSQ7o4UCrDA=="
}"#;

    const LITERAL_RECEIPT: &str = r#"{
  "mimvox_licence": 1,
  "payload": "eyJ2IjoxLCJsaWNlbmNlIjoiMGY4ZmFkNWItZDljYi00NjlmLWExNjUtNzA4Njc3Mjg5NTBlIiwiZGV2aWNlIjoiMDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWYiLCJzdGF0ZSI6ImFjdGl2ZSIsImF0IjoiMjAyNi0xMi0xNlQxMDowMDowMFoifQ==",
  "signature": "V/yJxAxp+5DLtEC6OnMsteYojKqErgh7PuaV2/LBwZsfeZtwpPRIGtPW2/EFPfzsTDtWXzCRpMG1vE1HECehAA=="
}"#;

    #[test]
    fn the_first_files_ever_signed_still_open() {
        let keys = [SigningKey::from_bytes(DEV_SEED_LITERAL).verifying_key()];
        assert_eq!(open::<Licence>(LITERAL_LICENCE, &keys), Ok(licence()));
        let expected = Receipt { device: "0123456789abcdef0123456789abcdef".into(), ..receipt(State::Active) };
        assert_eq!(open::<Receipt>(LITERAL_RECEIPT, &keys), Ok(expected));
    }
}
