use std::path::{Component, Path, PathBuf, Prefix};

use mimvox_engine_client::path::FullPath;
use std::time::{Duration, SystemTime};

use axum::Json;
use axum::body::Body;
use axum::extract::{Query, State};
use axum::http::{HeaderMap, StatusCode, header};
use axum::response::{IntoResponse, Response};
use futures_util::StreamExt;
use serde::Deserialize;
use serde_json::{Value, json};
use tokio::io::AsyncWriteExt;
use tokio_util::io::ReaderStream;

use crate::{ApiError, AppState};

pub const UPLOAD_MAX_AGE: Duration = Duration::from_secs(24 * 60 * 60);
const NAME_MAX_BYTES: usize = 200;

pub fn uploads_dir(data_dir: &FullPath) -> FullPath {
    data_dir.join("api/uploads")
}

fn served_roots(data_dir: &FullPath) -> [FullPath; 4] {
    [data_dir.join("outputs"), data_dir.join("tmp"), uploads_dir(data_dir), data_dir.join("design")]
}

/// The name the system gives `path` with every link followed.
async fn real_name(path: &FullPath) -> Option<FullPath> {
    let path = path.clone();
    tokio::task::spawn_blocking(move || path.canonicalize().ok()).await.ok().flatten()
}

/// `<books>/<book id>/segments/<NNN>.json`, a finished chapter's segment timing; nothing else under `books`.
fn is_segment_timing(path: &Path, books: &Path) -> bool {
    let Ok(rest) = path.strip_prefix(books) else {
        return false;
    };
    let parts: Vec<Component> = rest.components().collect();
    let [Component::Normal(id), Component::Normal(dir), Component::Normal(name)] = parts[..] else {
        return false;
    };
    let (Some(id), Some(name)) = (id.to_str(), name.to_str()) else {
        return false;
    };
    let id_char = |c: char| c.is_ascii_lowercase() || c.is_ascii_digit();
    let id_ok = id.starts_with(id_char) && id.chars().all(|c| id_char(c) || matches!(c, '_' | '-'));
    let number = name.strip_suffix(".json").unwrap_or("");
    id_ok && dir == "segments" && number.len() >= 3 && number.bytes().all(|b| b.is_ascii_digit())
}

pub fn prune_uploads(data_dir: &FullPath) {
    let Ok(entries) = uploads_dir(data_dir).read_dir() else {
        return;
    };
    let Some(cutoff) = SystemTime::now().checked_sub(UPLOAD_MAX_AGE) else {
        return;
    };
    for (path, entry) in entries {
        let old =
            entry.metadata().ok().filter(|m| m.is_file()).and_then(|m| m.modified().ok()).is_some_and(|t| t < cutoff);
        if old {
            let _ = path.remove_file();
        }
    }
}

/// The last path component, letters, digits, `.`, `-` and `_` only, at most [`NAME_MAX_BYTES`] bytes.
pub fn safe_name(name: &str) -> String {
    let base = name.rsplit(['/', '\\']).next().unwrap_or("");
    let cleaned: String =
        base.chars().map(|c| if c.is_alphanumeric() || matches!(c, '.' | '-' | '_') { c } else { '_' }).collect();
    let cleaned = cleaned.trim_start_matches('.');
    let cleaned = match cleaned.rsplit_once('.').filter(|(_, ext)| (1..=16).contains(&ext.len())) {
        _ if cleaned.len() <= NAME_MAX_BYTES => cleaned.to_string(),
        Some((stem, ext)) => format!("{}.{ext}", cut(stem, NAME_MAX_BYTES - ext.len() - 1)),
        None => cut(cleaned, NAME_MAX_BYTES).to_string(),
    };
    if cleaned.is_empty() { "upload".to_string() } else { cleaned }
}

fn cut(s: &str, max: usize) -> &str {
    let mut end = max.min(s.len());
    while !s.is_char_boundary(end) {
        end -= 1;
    }
    &s[..end]
}

/// `path` with `.` and `..` resolved without touching the filesystem; `None` unless it is absolute, and for Windows
/// verbatim (`\\?\`) and device (`\\.\`) paths.
fn lexical(path: &Path) -> Option<PathBuf> {
    let mut out = PathBuf::new();
    for component in path.components() {
        match component {
            Component::Prefix(p) if matches!(p.kind(), Prefix::Disk(_) | Prefix::UNC(..)) => out.push(component),
            Component::Prefix(_) => return None,
            Component::RootDir => out.push(component),
            Component::CurDir => {}
            Component::ParentDir => {
                out.pop();
            }
            Component::Normal(name) => out.push(name),
        }
    }
    out.is_absolute().then_some(out)
}

pub fn content_type(path: &Path) -> &'static str {
    let ext = path.extension().and_then(|e| e.to_str()).unwrap_or("").to_ascii_lowercase();
    match ext.as_str() {
        "wav" | "wave" => "audio/wav",
        "mp3" => "audio/mpeg",
        "flac" => "audio/flac",
        "ogg" | "oga" | "opus" => "audio/ogg",
        "m4a" | "m4b" => "audio/mp4",
        "aac" => "audio/aac",
        "aif" | "aiff" => "audio/aiff",
        "mp4" => "video/mp4",
        "m4v" => "video/x-m4v",
        "mov" => "video/quicktime",
        "mkv" => "video/x-matroska",
        "webm" => "video/webm",
        "avi" => "video/x-msvideo",
        "json" => "application/json",
        "txt" => "text/plain; charset=utf-8",
        "srt" => "application/x-subrip",
        "vtt" => "text/vtt",
        "sbv" => "text/plain; charset=utf-8",
        "png" => "image/png",
        "jpg" | "jpeg" => "image/jpeg",
        _ => "application/octet-stream",
    }
}

#[derive(Deserialize)]
pub struct UploadQuery {
    name: Option<String>,
}

pub(crate) fn too_large(max: u64) -> ApiError {
    ApiError::new(StatusCode::PAYLOAD_TOO_LARGE, "too_large", format!("uploads are limited to {max} bytes"))
}

/// A new file's path in the uploads folder, named after `name`.
pub(crate) fn new_upload(data_dir: &FullPath, name: &str) -> Result<FullPath, ApiError> {
    let dir = uploads_dir(data_dir);
    dir.create_dir_all().map_err(ApiError::internal)?;
    dir.child(format!("{}-{}", uuid::Uuid::new_v4(), safe_name(name)))
        .map_err(|refused| ApiError::bad_request(refused.to_string()))
}

pub async fn upload(
    State(st): State<AppState>,
    Query(q): Query<UploadQuery>,
    headers: HeaderMap,
    body: Body,
) -> Result<Json<Value>, ApiError> {
    let max = st.cfg.max_upload_bytes;
    let too_large = || too_large(max);
    let declared =
        headers.get(header::CONTENT_LENGTH).and_then(|v| v.to_str().ok()).and_then(|v| v.parse::<u64>().ok());
    if declared.is_some_and(|n| n > max) {
        return Err(too_large());
    }
    let path = new_upload(&st.cfg.data_dir, q.name.as_deref().unwrap_or(""))?;
    let mut file = tokio::fs::File::from_std(path.create().map_err(ApiError::internal)?);

    let mut size = 0u64;
    let mut stream = body.into_data_stream();
    let written: Result<(), ApiError> = async {
        while let Some(chunk) = stream.next().await {
            let chunk = chunk.map_err(|e| ApiError::bad_request(format!("the upload was cut off: {e}")))?;
            size += chunk.len() as u64;
            if size > max {
                return Err(too_large());
            }
            file.write_all(&chunk).await.map_err(ApiError::internal)?;
        }
        file.flush().await.map_err(ApiError::internal)
    }
    .await;
    drop(file);
    if let Err(e) = written {
        let _ = path.remove_file();
        return Err(e);
    }

    let data_dir = st.cfg.data_dir.clone();
    tokio::task::spawn_blocking(move || prune_uploads(&data_dir));
    Ok(Json(json!({ "path": path, "size_bytes": size })))
}

#[derive(Deserialize)]
pub struct DownloadQuery {
    path: String,
}

pub async fn download(State(st): State<AppState>, Query(q): Query<DownloadQuery>) -> Result<Response, ApiError> {
    let requested = Path::new(&q.path);
    if !requested.is_absolute() {
        return Err(ApiError::bad_request("path must be absolute"));
    }
    let not_found = || ApiError::new(StatusCode::NOT_FOUND, "not_found", "no such file");
    let forbidden = || {
        ApiError::new(
            StatusCode::FORBIDDEN,
            "forbidden",
            "only files under the data folder's outputs, tmp, api/uploads, design and books/<id>/segments are served",
        )
    };
    let roots = served_roots(&st.cfg.data_dir);
    let books = st.cfg.data_dir.join("books");
    // Checked before any filesystem access: on Windows even resolving a UNC path connects to (and authenticates with)
    // that host.
    let path = lexical(requested).ok_or_else(forbidden)?;
    let mut real_roots = Vec::new();
    for root in &roots {
        if let Some(real) = real_name(root).await {
            real_roots.push(real.to_path_buf());
        }
    }
    let real_books = real_name(&books).await.map(|b| b.to_path_buf());
    let lexical_roots: Vec<PathBuf> = roots.iter().filter_map(|r| lexical(r)).collect();
    if !lexical_roots.iter().chain(&real_roots).any(|r| path.starts_with(r))
        && !lexical(&books).iter().chain(&real_books).any(|b| is_segment_timing(&path, b))
    {
        return Err(forbidden());
    }
    let path = FullPath::full(path).map_err(|_| not_found())?;
    let real = real_name(&path).await.ok_or_else(not_found)?;
    if !real_roots.iter().any(|r| real.starts_with(r))
        && !real_books.as_deref().is_some_and(|b| is_segment_timing(&real, b))
    {
        return Err(forbidden());
    }
    // Before opening: Windows cannot open a folder as a file.
    let meta = real.metadata().map_err(|_| not_found())?;
    if !meta.is_file() {
        return Err(ApiError::bad_request("not a file"));
    }
    let file = tokio::fs::File::from_std(real.open().map_err(|_| not_found())?);
    let headers =
        [(header::CONTENT_TYPE, content_type(&real).to_string()), (header::CONTENT_LENGTH, meta.len().to_string())];
    Ok((headers, Body::from_stream(ReaderStream::new(file))).into_response())
}

fn rpc_read_roots(data_dir: &FullPath) -> [FullPath; 6] {
    [
        data_dir.join("outputs"),
        data_dir.join("tmp"),
        uploads_dir(data_dir),
        data_dir.join("design"),
        data_dir.join("books"),
        data_dir.join("voices"),
    ]
}

fn rpc_write_roots(data_dir: &FullPath) -> [FullPath; 3] {
    [data_dir.join("outputs"), data_dir.join("tmp"), uploads_dir(data_dir)]
}

/// Resolves `path` with symlinks followed even when the leaf (or trailing folders) does not exist yet.
async fn resolve_existing_prefix(path: PathBuf) -> Option<PathBuf> {
    tokio::task::spawn_blocking(move || {
        let mut tail = Vec::new();
        let mut cur = path.as_path();
        loop {
            if let Some(real) = FullPath::full(cur).ok().and_then(|p| p.canonicalize().ok()) {
                let mut out = real.to_path_buf();
                for part in tail.into_iter().rev() {
                    out.push(part);
                }
                return Some(out);
            }
            let name = cur.file_name()?;
            tail.push(name.to_os_string());
            cur = cur.parent()?;
        }
    })
    .await
    .ok()
    .flatten()
}

fn is_sensitive_data_file(path: &Path, data_roots: &[PathBuf]) -> bool {
    for root in data_roots {
        let Ok(rest) = path.strip_prefix(root) else { continue };
        let parts: Vec<&str> = rest
            .components()
            .filter_map(|c| match c {
                Component::Normal(s) => s.to_str(),
                _ => None,
            })
            .collect();
        match parts.as_slice() {
            ["api", name] if name.eq_ignore_ascii_case("token") || name.eq_ignore_ascii_case(".token.tmp") => {
                return true;
            }
            [name, ..]
                if name.eq_ignore_ascii_case("settings.json")
                    || name.eq_ignore_ascii_case("location.toml")
                    || name.to_ascii_lowercase().starts_with("licence") =>
            {
                return true;
            }
            _ => {}
        }
    }
    false
}

fn collect_rpc_paths<'a>(params: &'a Value, reads: &mut Vec<&'a str>, writes: &mut Vec<&'a str>) {
    let Some(obj) = params.as_object() else { return };
    for key in ["path", "bundle", "model_path", "index_path", "reference", "segments_path", "background"] {
        if let Some(s) = obj.get(key).and_then(Value::as_str).filter(|s| !s.trim().is_empty()) {
            reads.push(s);
        }
    }
    for key in ["dest", "out_path", "output"] {
        if let Some(s) = obj.get(key).and_then(Value::as_str).filter(|s| !s.trim().is_empty()) {
            writes.push(s);
        }
    }
    if let Some(arr) = obj.get("paths").and_then(Value::as_array) {
        for item in arr {
            if let Some(s) = item.as_str().filter(|s| !s.trim().is_empty()) {
                reads.push(s);
            }
        }
    }
    for key in ["parts", "images"] {
        if let Some(arr) = obj.get(key).and_then(Value::as_array) {
            for item in arr {
                if let Some(s) = item.get("path").and_then(Value::as_str).filter(|s| !s.trim().is_empty()) {
                    reads.push(s);
                }
            }
        }
    }
}

/// Guards file paths passed to `POST /rpc`: always blocks Mimvox's own secret/config files (token, licence, settings),
/// and when `sandbox` is true confines all read and write paths to the API's allowed subfolders under `data_dir`.
pub(crate) async fn check_rpc_paths(data_dir: &FullPath, params: &Value, sandbox: bool) -> Result<(), ApiError> {
    let mut reads = Vec::new();
    let mut writes = Vec::new();
    collect_rpc_paths(params, &mut reads, &mut writes);
    if reads.is_empty() && writes.is_empty() {
        return Ok(());
    }
    let forbidden = |msg: &str| ApiError::new(StatusCode::FORBIDDEN, "forbidden", msg);
    let mut data_roots = Vec::new();
    if let Some(lex) = lexical(data_dir) {
        data_roots.push(lex);
    }
    if let Some(real) = real_name(data_dir).await {
        data_roots.push(real.to_path_buf());
    }
    let check_one = |raw: &str, write: bool, lex_roots: &[PathBuf], real_roots: &[PathBuf]| {
        let raw = raw.to_owned();
        let data_roots = data_roots.clone();
        let lex_roots = lex_roots.to_vec();
        let real_roots = real_roots.to_vec();
        async move {
            let req = Path::new(&raw);
            let Some(lex) = lexical(req) else {
                if sandbox {
                    return Err(forbidden("RPC file paths must be absolute paths within the data folder"));
                }
                return Ok(());
            };
            if is_sensitive_data_file(&lex, &data_roots) {
                return Err(forbidden("access to Mimvox credentials and configuration files via RPC is forbidden"));
            }
            if sandbox && !lex_roots.iter().chain(&real_roots).any(|r| lex.starts_with(r)) {
                return Err(forbidden(if write {
                    "RPC output paths must stay under the data folder's outputs, tmp or api/uploads"
                } else {
                    "RPC input paths must stay under the data folder's allowed subfolders"
                }));
            }
            if let Some(resolved) = resolve_existing_prefix(lex).await {
                if is_sensitive_data_file(&resolved, &data_roots) {
                    return Err(forbidden("access to Mimvox credentials and configuration files via RPC is forbidden"));
                }
                if sandbox && !real_roots.iter().chain(&lex_roots).any(|r| resolved.starts_with(r)) {
                    return Err(forbidden(if write {
                        "RPC output paths must stay under the data folder's outputs, tmp or api/uploads"
                    } else {
                        "RPC input paths must stay under the data folder's allowed subfolders"
                    }));
                }
            }
            Ok(())
        }
    };

    let mut read_lex = Vec::new();
    let mut read_real = Vec::new();
    let mut write_lex = Vec::new();
    let mut write_real = Vec::new();
    if sandbox {
        for r in rpc_read_roots(data_dir) {
            if let Some(lex) = lexical(&r) {
                read_lex.push(lex);
            }
            if let Some(real) = resolve_existing_prefix(r.to_path_buf()).await {
                read_real.push(real);
            }
        }
        for r in rpc_write_roots(data_dir) {
            if let Some(lex) = lexical(&r) {
                write_lex.push(lex);
            }
            if let Some(real) = resolve_existing_prefix(r.to_path_buf()).await {
                write_real.push(real);
            }
        }
    }
    for raw in reads {
        check_one(raw, false, &read_lex, &read_real).await?;
    }
    for raw in writes {
        check_one(raw, true, &write_lex, &write_real).await?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names_are_made_safe() {
        assert_eq!(safe_name("voice.wav"), "voice.wav");
        assert_eq!(safe_name("../../etc/passwd"), "passwd");
        assert_eq!(safe_name("C:\\Users\\me\\my take (1).mp3"), "my_take__1_.mp3");
        assert_eq!(safe_name("..."), "upload");
        assert_eq!(safe_name(""), "upload");
        assert_eq!(safe_name(".hidden"), "hidden");
        assert_eq!(safe_name("книга.epub"), "книга.epub");
        let long = format!("{}.flac", "a".repeat(300));
        let short = safe_name(&long);
        assert_eq!(short.len(), NAME_MAX_BYTES);
        assert!(short.ends_with(".flac"));
        let cjk = safe_name(&format!("{}.mp3", "書".repeat(300)));
        assert!(cjk.len() <= NAME_MAX_BYTES && cjk.ends_with(".mp3"), "{cjk}");
        let no_ext = safe_name(&"ж".repeat(300));
        assert!(no_ext.len() <= NAME_MAX_BYTES && no_ext.chars().all(|c| c == 'ж'));
    }

    #[test]
    fn only_segment_timing_files_under_books() {
        let books = Path::new("/data/books");
        let ok = |s: &str| is_segment_timing(&books.join(s), books);
        assert!(ok("my-book_2/segments/001.json"));
        assert!(ok("b/segments/1234.json"));
        for bad in [
            "b/book.json",
            "b/state.json",
            "b/work/001.pcm",
            "b/work/001.segments.json",
            "b/stats/001.json",
            "b/segments/01.json",
            "b/segments/abc.json",
            "b/segments/001.json/x",
            "b/segments",
            "Book/segments/001.json",
            "-b/segments/001.json",
            "b/x/segments/001.json",
        ] {
            assert!(!ok(bad), "{bad}");
        }
        assert!(!is_segment_timing(Path::new("/data/outputs/b/segments/001.json"), books));
    }

    #[test]
    fn lexical_paths() {
        let p = |s: &str| lexical(Path::new(s));
        assert_eq!(p("relative/x"), None);
        #[cfg(unix)]
        {
            assert_eq!(p("/data/outputs/../secret"), Some(PathBuf::from("/data/secret")));
            assert_eq!(p("/data/./outputs/a.wav"), Some(PathBuf::from("/data/outputs/a.wav")));
            assert_eq!(p("/../../etc/passwd"), Some(PathBuf::from("/etc/passwd")));
        }
        #[cfg(windows)]
        {
            assert_eq!(p(r"C:\data\outputs\..\secret"), Some(PathBuf::from(r"C:\data\secret")));
            assert_eq!(p(r"\\?\C:\data\outputs\a.wav"), None);
            assert_eq!(p(r"\\?\UNC\host\share\a.wav"), None);
            assert_eq!(p(r"\\.\pipe\x"), None);
            assert!(!p(r"\\attacker\s\x").unwrap().starts_with(r"C:\data\outputs"));
        }
    }

    #[tokio::test]
    async fn rpc_paths_block_sensitive_files_and_sandbox_escape() {
        let dir = FullPath::full(std::env::temp_dir().join(format!("mimvox-rpc-guard-{}", uuid::Uuid::new_v4())))
            .unwrap();
        std::fs::create_dir_all(dir.join("outputs")).unwrap();
        std::fs::create_dir_all(dir.join("api")).unwrap();
        let token = dir.join("api/token");
        std::fs::write(&token, "secret\n").unwrap();
        let ok_in = dir.join("outputs/sample.wav");
        std::fs::write(&ok_in, b"wav").unwrap();
        let outside = std::env::temp_dir().join("mimvox-outside-secret.txt");

        // Token file is always refused, even when sandbox is off.
        assert!(check_rpc_paths(&dir, &json!({ "path": token }), false).await.is_err());
        assert!(check_rpc_paths(&dir, &json!({ "path": dir.join("settings.json") }), false).await.is_err());

        // Under sandbox mode, outside reads and writes are refused while allowed roots pass.
        assert!(check_rpc_paths(&dir, &json!({ "path": outside }), true).await.is_err());
        assert!(check_rpc_paths(&dir, &json!({ "dest": outside }), true).await.is_err());
        assert!(check_rpc_paths(&dir, &json!({ "dest": dir.join("voices/v1/voice.json") }), true).await.is_err());
        assert!(check_rpc_paths(&dir, &json!({ "path": ok_in }), true).await.is_ok());
        assert!(check_rpc_paths(&dir, &json!({ "dest": dir.join("outputs/sub.srt") }), true).await.is_ok());

        let _ = std::fs::remove_dir_all(&dir);
    }
}
