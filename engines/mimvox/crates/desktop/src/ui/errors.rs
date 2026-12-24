use crate::engine::path::{Refusal, Refused};
use crate::engine::protocol::EngineError;
use crate::i18n::t;
use serde_json::Value;

pub fn no_mic() -> String {
    t("errors.no_mic")
}

pub fn not_saved() -> String {
    t("errors.not_saved")
}

/// Why a file the user gave cannot be read, as a sentence.
pub fn cannot_open(refused: &Refused) -> String {
    match refused.refusal {
        Refusal::Missing | Refusal::Denied => t("paths.open_failed"),
        Refusal::TooLong => t("paths.open_too_long"),
        _ => t("paths.open_not_file"),
    }
}

/// Why a file cannot be saved where and as the user chose, as a sentence.
pub fn cannot_save(refused: &Refused) -> String {
    match refused.refusal {
        Refusal::Missing => t("paths.save_no_folder"),
        Refusal::TooLong => t("paths.save_too_long"),
        Refusal::Denied => t("paths.save_denied"),
        _ => t("paths.save_bad_name"),
    }
}

/// The sentence for a code when the engine's own message cannot be shown.
pub fn for_code(code: &str) -> String {
    match code {
        "busy" => t("errors.busy"),
        "not_ready" => t("errors.not_ready"),
        "not_found" => t("errors.not_found"),
        "bad_request" => t("errors.bad_request"),
        "no_memory" => t("errors.no_memory"),
        "cancelled" => t("errors.cancelled"),
        "paused" => t("errors.paused"),
        "bad_response" => t("errors.bad_response"),
        _ => t("errors.unknown"),
    }
}

/// What the screen says for an engine error.
pub fn say(e: &EngineError) -> String {
    say_or(e, &for_code(&e.code))
}

/// The engine's sentence when it is a plain one, else `fallback` (the screen's own words), except for the codes whose
/// sentence says what to do.
pub fn say_or(e: &EngineError, fallback: &str) -> String {
    if e.reason_is(super::licence::ORIGIN_UNKNOWN) {
        return t("licence.origin_refused");
    }
    plain(&e.code, &e.message, e.detail.as_deref(), fallback)
}

/// [`say`] for the `{"code","message","detail"?}` of a `*.error` event.
pub fn say_event(data: &Value, fallback: &str) -> String {
    let get = |k: &str| data.get(k).and_then(Value::as_str);
    plain(get("code").unwrap_or("internal"), get("message").unwrap_or(""), get("detail"), fallback)
}

fn plain(code: &str, message: &str, detail: Option<&str>, fallback: &str) -> String {
    let message = message.trim();
    let shown = !message.is_empty() && !technical(message);
    if detail.is_some() || (!shown && !message.is_empty()) {
        eprintln!("mimvox: engine error {code}: {message} ({})", detail.unwrap_or(""));
    }
    if shown {
        return super::shell::sentence(message);
    }
    match code {
        "busy" | "not_ready" | "no_memory" | "cancelled" | "paused" | "bad_response" => for_code(code),
        _ => fallback.to_owned(),
    }
}

/// Logs a technical error and returns the sentence for the screen.
pub fn logged(sentence: &str, error: impl std::fmt::Display) -> String {
    eprintln!("mimvox: {sentence} {error}");
    sentence.to_owned()
}

/// Text a person should not be shown: exception names, stack text, HTTP codes, file paths, code identifiers.
pub fn technical(text: &str) -> bool {
    const MARKS: [&str; 10] =
        ["Error:", "Exception", "Traceback", "errno", "Errno", "HTTP", "urlopen", "exit code", "stderr", "::"];
    if MARKS.iter().any(|m| text.contains(m)) || text.contains(['_', '{', '}', '<', '\\', '|']) {
        return true;
    }
    let words: Vec<&str> =
        text.split_whitespace().map(|w| w.trim_matches(|c: char| "()[],;:.!?\"".contains(c))).collect();
    words.windows(2).any(|p| p[0] == "Error" && status_code(p[1]))
        || words.iter().any(|w| exception_name(w) || path_like(w) || quoted_name(w))
}

fn exception_name(w: &str) -> bool {
    let w = w.trim_matches('\'');
    w.chars().next().is_some_and(char::is_uppercase)
        && ["Error", "Exception", "Warning"].iter().any(|end| w.len() > end.len() && w.ends_with(end))
}

fn path_like(w: &str) -> bool {
    let w = w.trim_matches('\'');
    let slashes = w.matches('/').count();
    let drive = w.len() > 2 && w.as_bytes()[1] == b':' && w.as_bytes()[0].is_ascii_alphabetic();
    let file_after_slash = w.rsplit_once('/').is_some_and(|(_, name)| name.contains('.'));
    w.starts_with('/') || w.starts_with("~/") || drive || slashes >= 2 || (slashes == 1 && file_after_slash)
}

/// `'en'`, `'voice_id'`: a value or parameter as code prints it.
fn quoted_name(w: &str) -> bool {
    w.len() > 2
        && w.starts_with('\'')
        && w.ends_with('\'')
        && w[1..w.len() - 1].chars().all(|c| c.is_ascii_alphanumeric() || "-.".contains(c))
}

fn status_code(w: &str) -> bool {
    w.len() == 3 && w.starts_with(['4', '5']) && w.chars().all(|c| c.is_ascii_digit())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::Path;

    const CODES: [&str; 11] = [
        "busy",
        "not_ready",
        "not_found",
        "bad_request",
        "no_memory",
        "cancelled",
        "paused",
        "bad_response",
        "internal",
        "model_missing",
        "",
    ];

    #[test]
    fn technical_text_is_caught() {
        for text in [
            "HTTP Error 503: Service Unavailable",
            "<urlopen error timed out>",
            "ValueError: bad value",
            "Training failed: OSError",
            "no voice model speaks 'en' (available: )",
            "cannot read /home/someone/.local/share/mimvox/voices/a/voice.json",
            r"cannot read C:\Users\someone\voice.json",
            "Traceback (most recent call last)",
            "[Errno 28] No space left on device",
            "'voice_id' must be a voice id",
            "segments must be a list of {start, end, text}",
            "Training failed in the train step (exit code 1)",
            "dataset_dir has no part<N> audio files",
            "Error 404 Not Found",
        ] {
            assert!(technical(text), "not caught: {text}");
        }
    }

    #[test]
    fn plain_sentences_pass() {
        for text in [
            "This voice has no recording yet. Record or add one first.",
            "Install it in Settings > Modules.",
            "Chapter 1/3 is ready.",
            "The voice's clip and/or its text is missing.",
            "Mimvox cannot read .xyz files. It reads .txt, .epub, .docx.",
            "The picture photo.jpg cannot be read.",
            "The description is longer than 500 characters: make it shorter.",
            "The book is too long: it has 2,500,000 characters, and at most 2,000,000 can be read.",
        ] {
            assert!(!technical(text), "flagged: {text}");
        }
    }

    #[test]
    fn a_refused_path_is_said_plainly() {
        use Refusal::*;
        for refusal in [NotFull, Changed, Missing, NotFile, NotFolder, TooLong, Denied, Listed] {
            let refused = Refused { refusal, detail: String::new() };
            let folder = crate::ui::onboarding::folder_refused(&refused);
            for said in [cannot_open(&refused), cannot_save(&refused), folder] {
                assert!(said.ends_with('.') && !technical(&said), "{refusal:?}: {said}");
            }
        }
    }

    /// What the app shows for each engine error message (as sent, with every `{...}` filled with the worst value it
    /// could hold), and the app's own error sentences.
    #[test]
    fn no_technical_text_reaches_the_screen() {
        let mut shown: Vec<String> = CODES.iter().map(|c| for_code(c)).collect();
        shown.extend([no_mic(), not_saved()]);
        let messages = engine_messages(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../engine/src/mimvox_engine"));
        assert!(messages.len() > 300, "found only {} engine messages", messages.len());
        for (code, message) in &messages {
            let e = EngineError::new(code, message.clone()).with_detail("ValueError: /tmp/x.wav");
            shown.push(say(&e));
            shown.push(say_or(&e, "The result could not be deleted."));
        }
        let own = app_sentences(&Path::new(env!("CARGO_MANIFEST_DIR")).join("src/ui"));
        assert!(own.len() > 50, "found only {} app sentences", own.len());
        shown.extend(own);
        for text in shown {
            assert!(!technical(&text), "the app would show: {text}");
        }
    }

    /// Only `bad_request` may carry a program's wording (a parameter name): the app sends valid requests, and the API
    /// is what reads those.
    #[test]
    fn engine_messages_are_plain_where_people_meet_them() {
        let messages = engine_messages(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../engine/src/mimvox_engine"));
        let bad: Vec<_> = messages.iter().filter(|(code, m)| code != "bad_request" && technical(m)).collect();
        assert!(bad.is_empty(), "{bad:#?}");
    }

    /// The text of every danger toast and every fallback given to [`say_or`], [`say_event`] and [`logged`].
    fn app_sentences(ui: &Path) -> Vec<String> {
        let english: serde_json::Map<String, serde_json::Value> =
            serde_json::from_str(crate::i18n::Lang::En.source()).unwrap();
        let mut out = Vec::new();
        for path in rs_files(ui) {
            let src = std::fs::read_to_string(&path).unwrap();
            for (call, arg) in [("toast(", 2), ("say_or(", 1), ("say_event(", 1), ("logged(", 0)] {
                for args in calls(&src, call) {
                    let parts = split_args(&args);
                    if call == "toast(" && parts.get(1).is_none_or(|t| !t.contains("Danger")) {
                        continue;
                    }
                    let Some(a) = parts.get(arg).filter(|a| a.contains('"')) else { continue };
                    if is_lookup(a) {
                        let key = a.split('"').nth(1).unwrap_or_default();
                        let text = english.get(key).and_then(|v| v.as_str());
                        out.push(plain(text.unwrap_or_else(|| panic!("no English text for {key}"))));
                    } else {
                        out.push(render(a));
                    }
                }
            }
        }
        out
    }

    /// An English text with each `{name}` filled by a plain word.
    fn plain(text: &str) -> String {
        let mut out = String::new();
        let mut rest = text;
        while let Some((before, after)) = rest.split_once('{') {
            out.push_str(before);
            out.push_str("Anna");
            rest = after.split_once('}').map_or("", |(_, r)| r);
        }
        out + rest
    }

    /// Holds a key given to `t`, `tf` or `tn`, whose English text is the sentence shown.
    fn is_lookup(arg: &str) -> bool {
        ["t(", "tf(", "tn("].iter().any(|call| {
            arg.match_indices(call).any(|(i, _)| !arg[..i].ends_with(|c: char| c.is_alphanumeric() || c == '_'))
        })
    }

    fn rs_files(dir: &Path) -> Vec<std::path::PathBuf> {
        let mut out = Vec::new();
        for entry in std::fs::read_dir(dir).unwrap().flatten() {
            let path = entry.path();
            if path.is_dir() {
                out.extend(rs_files(&path));
            } else if path.extension().is_some_and(|e| e == "rs") && !path.ends_with("errors.rs") {
                out.push(path);
            }
        }
        out
    }

    /// `(code, message)` of every `EngineError(...)`, `OpError(...)` and `"message": ...` in the engine, with each
    /// `{...}` filled in as the worst value it could hold; a `t("key")` is its text in the engine's `en.json`.
    fn engine_messages(root: &Path) -> Vec<(String, String)> {
        let english: serde_json::Map<String, Value> =
            serde_json::from_str(&std::fs::read_to_string(root.join("locales/en.json")).unwrap()).unwrap();
        let text = |arg: &str| -> String {
            if !is_lookup(arg) {
                return render(arg);
            }
            let key = arg.split('"').nth(1).unwrap_or_default();
            let found = english.get(key).or_else(|| english.get(&format!("{key}.other"))).and_then(Value::as_str);
            let found = found.unwrap_or_else(|| panic!("no English text for {key} in the engine"));
            render(&format!("\"{}\"", found.replace('\\', "\\\\").replace('"', "\\\"")))
        };
        let mut out = Vec::new();
        let mut stack = vec![root.to_path_buf()];
        while let Some(dir) = stack.pop() {
            for entry in std::fs::read_dir(&dir).unwrap().flatten() {
                let path = entry.path();
                if path.is_dir() {
                    stack.push(path);
                } else if path.extension().is_some_and(|e| e == "py") {
                    let src = std::fs::read_to_string(&path).unwrap();
                    for call in ["EngineError(", "OpError(", "SpeechError(", "WorkerError("] {
                        for args in calls(&src, call) {
                            let parts = split_args(&args);
                            if parts.len() >= 2 {
                                let code = literal(&parts[0]).unwrap_or_else(|| "internal".into());
                                out.push((code, text(&parts[1])));
                            }
                        }
                    }
                    for (at, _) in src.match_indices("\"message\": ") {
                        let rest = &src[at + "\"message\": ".len()..];
                        let value = split_args(&format!("{})", rest.split(['}', '\n']).next().unwrap_or("")));
                        if let Some(v) = value.first().filter(|v| v.contains('"')) {
                            out.push(("internal".into(), text(v)));
                        }
                    }
                }
            }
        }
        out
    }

    fn calls(src: &str, name: &str) -> Vec<String> {
        src.match_indices(name)
            .filter(|(at, _)| !src[..*at].ends_with(|c: char| c.is_alphanumeric() || c == '_'))
            .filter(|(at, _)| !src[..*at].trim_end().ends_with("class"))
            .map(|(at, _)| {
                let rest = &src[at + name.len()..];
                let (mut depth, mut quote) = (1, None::<char>);
                let mut end = rest.len();
                for (i, c) in rest.char_indices() {
                    match (quote, c) {
                        (Some(q), _) if c == q && !rest[..i].ends_with('\\') => quote = None,
                        (Some(_), _) => {}
                        (None, '"' | '\'') => quote = Some(c),
                        (None, '(' | '[' | '{') => depth += 1,
                        (None, ')' | ']' | '}') => {
                            depth -= 1;
                            if depth == 0 {
                                end = i;
                                break;
                            }
                        }
                        _ => {}
                    }
                }
                rest[..end].to_owned()
            })
            .collect()
    }

    fn split_args(args: &str) -> Vec<String> {
        let (mut out, mut cur, mut depth, mut quote) = (Vec::new(), String::new(), 0, None::<char>);
        for c in args.chars() {
            match (quote, c) {
                (Some(q), _) if c == q && !cur.ends_with('\\') => quote = None,
                (Some(_), _) => {}
                (None, '"' | '\'') => quote = Some(c),
                (None, '(' | '[' | '{') => depth += 1,
                (None, ')' | ']' | '}') if depth == 0 => break,
                (None, ')' | ']' | '}') => depth -= 1,
                (None, ',') if depth == 0 => {
                    out.push(std::mem::take(&mut cur).trim().to_owned());
                    continue;
                }
                _ => {}
            }
            cur.push(c);
        }
        if !cur.trim().is_empty() {
            out.push(cur.trim().to_owned());
        }
        out
    }

    fn literal(arg: &str) -> Option<String> {
        let a = arg.trim();
        let q = a.chars().next().filter(|c| *c == '"' || *c == '\'')?;
        a.strip_prefix(q)?.strip_suffix(q).map(str::to_owned)
    }

    /// Joins the string literals of an argument; `{name}` becomes a path, an exception or a code value.
    fn render(arg: &str) -> String {
        let mut text = String::new();
        let mut chars = arg.chars().peekable();
        while let Some(c) = chars.next() {
            if c != '"' && c != '\'' {
                continue;
            }
            let mut piece = String::new();
            while let Some(d) = chars.next() {
                if d == '\\' {
                    piece.extend(chars.next());
                } else if d == c {
                    break;
                } else {
                    piece.push(d);
                }
            }
            text.push_str(&piece);
        }
        let mut out = String::new();
        let mut rest = text.as_str();
        while let Some(open) = rest.find('{') {
            out.push_str(&rest[..open]);
            let Some(close) = rest[open..].find('}') else { break };
            let expr = &rest[open + 1..open + close];
            out.push_str(match expr {
                e if e.contains("exc") || e == "e" || e.contains("__name__") || e.contains("tail") => "ValueError: bad",
                e if ["path", "dest", "folder", "root", "ref", "side", "image", "ds_dir"]
                    .iter()
                    .any(|n| e.contains(n)) =>
                {
                    "/home/someone/file.wav"
                }
                e if e.ends_with("!r") => "'xx'",
                _ => "3",
            });
            rest = &rest[open + close + 1..];
        }
        out.push_str(rest);
        out
    }
}
