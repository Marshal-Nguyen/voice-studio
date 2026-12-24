mod engine;
mod remote;
mod score;

use anyhow::{Context, Result, bail};
use clap::Parser;
use engine::Engine;
use remote::{Backend, Machine, Os, Remote};
use serde::Deserialize;
use serde_json::{Value, json};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{Duration, Instant};

const EN_TEXT: &str = "The old lighthouse keeper walked along the shore every evening before sunset.";
const UK_TEXT: &str = "Старий доглядач маяка щовечора гуляв берегом перед заходом сонця.";
const MAX_WER: f64 = 0.25;
const MODELS: [&str; 7] = ["omnivoice", "voxcpm", "chatterbox", "zonos", "dots", "qwen", "holos"];
const MINUTE: Duration = Duration::from_secs(60);

/// Installs the commit on every test machine from scratch, speaks a sentence with each voice-cloning model, checks
/// it with Whisper and prints a pass or fail table. Run it before tagging a version.
#[derive(Parser)]
struct Args {
    /// The commit to check.
    #[arg(long, default_value = "HEAD")]
    rev: String,
    /// The test machines (default: <config dir>/mimvox-release-check/machines.toml).
    #[arg(long)]
    machines: Option<PathBuf>,
    /// Only the machine with this name.
    #[arg(long)]
    only: Option<String>,
    /// Leave the test folder on the machines.
    #[arg(long)]
    keep: bool,
}

#[derive(Deserialize)]
struct Machines {
    machine: Vec<Machine>,
}

struct Row {
    machine: String,
    check: String,
    outcome: Outcome,
    detail: String,
}

#[derive(PartialEq)]
enum Outcome {
    Pass,
    Fail,
    Skipped,
}

fn main() -> Result<()> {
    let args = Args::parse();
    let config = match args.machines {
        Some(path) => path,
        None => dirs::config_dir().context("no config folder")?.join("mimvox-release-check/machines.toml"),
    };
    let text = std::fs::read_to_string(&config).with_context(|| format!("reading {}", config.display()))?;
    let mut machines = toml::from_str::<Machines>(&text).with_context(|| format!("in {}", config.display()))?.machine;
    if let Some(only) = &args.only {
        machines.retain(|m| &m.name == only);
        if machines.is_empty() {
            bail!("{} has no machine named {only}", config.display());
        }
    }

    let top = git(&["rev-parse", "--show-toplevel"])?;
    let commit = git(&["rev-parse", "--verify", &format!("{}^{{commit}}", args.rev)])?;
    let logs = Path::new(&top).join("target/release-check");
    std::fs::create_dir_all(&logs)?;
    let archive = logs.join("source.tar");
    git(&["archive", "--format=tar", "-o", &archive.to_string_lossy(), &commit])?;
    println!("Checking {commit}; logs in {}", logs.display());

    let rows: Vec<Row> = std::thread::scope(|scope| {
        let runs: Vec<_> = machines
            .iter()
            .map(|machine| {
                let (logs, archive) = (&logs, &archive);
                scope.spawn(move || check_machine(machine, logs, archive, args.keep))
            })
            .collect();
        runs.into_iter().flat_map(|run| run.join().expect("a machine's check panicked")).collect()
    });

    println!("\nRelease check of {}\n", &commit[..12]);
    println!("| Machine | Check | Result | Details |\n| --- | --- | --- | --- |");
    for row in &rows {
        let outcome = match row.outcome {
            Outcome::Pass => "pass",
            Outcome::Fail => "**fail**",
            Outcome::Skipped => "skipped",
        };
        println!("| {} | {} | {outcome} | {} |", row.machine, row.check, row.detail.replace('|', "\\|"));
    }
    if rows.iter().any(|r| r.outcome == Outcome::Fail) {
        std::process::exit(1);
    }
    Ok(())
}

fn git(args: &[&str]) -> Result<String> {
    let out = Command::new("git").args(args).output()?;
    if !out.status.success() {
        bail!("git {}: {}", args.join(" "), String::from_utf8_lossy(&out.stderr).trim());
    }
    Ok(String::from_utf8_lossy(&out.stdout).trim().to_owned())
}

fn say(machine: &Machine, text: &str) {
    println!("[{}] {text}", machine.name);
}

fn check_machine(machine: &Machine, logs: &Path, archive: &Path, keep: bool) -> Vec<Row> {
    let mut rows = Vec::new();
    let row = |check: &str, outcome, detail: String| Row {
        machine: machine.name.clone(),
        check: check.to_owned(),
        outcome,
        detail,
    };
    let remote = match Remote::connect(machine) {
        Ok(remote) => remote,
        Err(error) => return vec![row("setup", Outcome::Fail, format!("{error:#}"))],
    };
    match install(&remote, logs, archive) {
        Ok(detail) => rows.push(row("setup", Outcome::Pass, detail)),
        Err(error) => rows.push(row("setup", Outcome::Fail, format!("{error:#}"))),
    }
    if rows[0].outcome == Outcome::Pass || has_runtime(&remote) {
        rows.extend(speak_all(&remote, logs).into_iter().map(|(check, outcome, detail)| row(check, outcome, detail)));
    }
    if !keep {
        say(machine, "deleting the test folder");
        if let Err(error) = remote.remove_test_dir() {
            rows.push(row("cleanup", Outcome::Fail, format!("{error:#}")));
        }
    }
    rows
}

fn has_runtime(remote: &Remote) -> bool {
    runtime_python(remote).is_ok()
}

fn runtime_python(remote: &Remote) -> Result<String> {
    let path = remote.quote(&remote.path("data/runtime.toml"));
    let text = remote.output(&match remote.machine.os {
        Os::Linux => format!("cat {path}"),
        Os::Windows => format!("type {path}"),
    })?;
    let runtime: toml::Table = toml::from_str(&text)?;
    runtime
        .get("python")
        .and_then(|p| p.get("engine"))
        .and_then(|e| e.as_str())
        .map(str::to_owned)
        .context("runtime.toml has no [python] engine")
}

/// A fresh test folder with the archive unpacked, uv's Python 3.12 inside it and setup run; the setup time.
fn install(remote: &Remote, logs: &Path, archive: &Path) -> Result<String> {
    let machine = remote.machine;
    say(machine, "deleting an earlier test folder and copying the source");
    remote.remove_test_dir()?;
    let q = |rel: &str| remote.quote(&remote.path(rel));
    remote.output(&match machine.os {
        Os::Linux => format!("mkdir -p {} {}", q("src"), q("config")),
        Os::Windows => format!("mkdir {} {}", q("src"), q("localappdata")),
    })?;
    remote.copy(archive, "src.tar")?;
    remote.output(&match machine.os {
        Os::Linux => format!("tar -xf {} -C {} && rm {}", q("src.tar"), q("src"), q("src.tar")),
        Os::Windows => format!("tar -xf {} -C {} && del {}", q("src.tar"), q("src"), q("src.tar")),
    })?;

    say(machine, "installing Python 3.12 for setup");
    let uv = remote.quote(&remote.uv());
    let cache = format!("--cache-dir {}", q("bootstrap/cache"));
    remote.output(&format!(
        "{uv} {cache} python install 3.12 --install-dir {} --no-bin --no-registry",
        q("bootstrap/python")
    ))?;
    let python = remote
        .output(&format!(
            "{}{uv} {cache} python find 3.12 --managed-python",
            remote.env(&[("UV_PYTHON_INSTALL_DIR", remote.path("bootstrap/python"))])
        ))?
        .trim()
        .to_owned();

    let log = logs.join(format!("{}-setup.log", machine.name));
    say(machine, &format!("running setup, log: {}", log.display()));
    let mut vars = remote.isolation();
    vars.push(("MIMVOX_UV", remote.uv()));
    let backend = match machine.backend {
        Backend::Gpu => "--gpu",
        Backend::Cpu => "--cpu",
    };
    let cd = match machine.os {
        Os::Linux => "cd",
        Os::Windows => "cd /d",
    };
    let script = format!(
        "{cd} {} && {}{} tools/setup/setup.py --data-dir {} --yes --skip-toolchain {backend} 2>&1",
        q("src"),
        remote.env(&vars),
        remote.quote(&python),
        q("data"),
    );
    let started = Instant::now();
    let code = remote.run_logged(&script, &log)?;
    let minutes = started.elapsed().as_secs() / 60;
    if code != 0 {
        bail!("exit code {code} after {minutes} min, see {}", log.display());
    }
    say(machine, &format!("setup done in {minutes} min"));
    Ok(format!("{minutes} min"))
}

type Line = (&'static str, Outcome, String);

/// One engine per model, as a model's workers stay loaded and an 8 GB machine has no room for the next one.
fn speak_all(remote: &Remote, logs: &Path) -> Vec<Line> {
    let machine = remote.machine;
    let engine_python = match runtime_python(remote) {
        Ok(python) => python,
        Err(error) => return vec![("engine", Outcome::Fail, format!("{error:#}"))],
    };
    let mut voices = [None, None];
    let mut rows = Vec::new();
    for model in MODELS {
        if let Some(reason) = machine.skip.get(model) {
            rows.push((model, Outcome::Skipped, reason.clone()));
            continue;
        }
        let log = logs.join(format!("{}-{model}-engine.log", machine.name));
        say(machine, &format!("{model}: starting the engine, log: {}", log.display()));
        let (outcome, detail) = match run_engine(remote, &engine_python, &log, model, &mut voices) {
            Ok(result) => result,
            Err(error) => (Outcome::Fail, format!("{error:#}")),
        };
        say(machine, &format!("{model}: {detail}"));
        rows.push((model, outcome, detail));
    }
    rows
}

fn run_engine(
    remote: &Remote,
    python: &str,
    log: &Path,
    model: &str,
    voices: &mut [Option<String>; 2],
) -> Result<(Outcome, String)> {
    let mut vars = remote.isolation();
    vars.push(("PYTHONPATH", remote.path("src/engine/src")));
    let script = format!(
        "{}{} -m mimvox_engine serve --runtime {} --data-dir {}",
        remote.env(&vars),
        remote.quote(python),
        remote.quote(&remote.path("data/runtime.toml")),
        remote.quote(&remote.path("data")),
    );
    let mut engine = Engine::new(remote.spawn(&script, log)?);
    let result = speak_with(&mut engine, remote, model, voices);
    engine.shutdown();
    result
}

fn speak_with(
    engine: &mut Engine,
    remote: &Remote,
    model: &str,
    voices: &mut [Option<String>; 2],
) -> Result<(Outcome, String)> {
    let ready = engine.event(&["ready"], 10 * MINUTE).context("waiting for the engine to start")?;
    let hello = &ready["data"];
    if hello["models"]["tts"] == "loading" {
        engine
            .wait_for(20 * MINUTE, |v| v["event"] == "models" && v["data"]["tts"] != "loading")
            .context("waiting for the speech model")?;
    }
    let present = if model == "holos" {
        hello["components"].as_array().is_some_and(|c| c.iter().any(|c| c == "ukrainian"))
    } else {
        hello["speech_models"].as_array().is_some_and(|m| m.iter().any(|m| m["id"] == model))
    };
    if !present {
        return Ok((Outcome::Fail, "not installed".to_owned()));
    }

    let (slot, lang, sample) = if model == "holos" { (1, "uk", "sample_uk.mp3") } else { (0, "en", "sample_en.mp3") };
    if voices[slot].is_none() {
        let reference = remote.path(&format!("src/docs/samples/{sample}"));
        let params = json!({"name": format!("Release check {lang}"), "reference_path": reference, "language": lang});
        let voice = engine.call("voices.import", params, 10 * MINUTE).with_context(|| format!("importing {sample}"))?;
        voices[slot] = Some(voice["voice"]["id"].as_str().context("voices.import gave no id")?.to_owned());
    }
    speak(engine, model, voices[slot].as_deref().expect("imported above"), lang)
}

fn speak(engine: &mut Engine, model: &str, voice: &str, lang: &str) -> Result<(Outcome, String)> {
    let text = if lang == "uk" { UK_TEXT } else { EN_TEXT };
    let mut params = json!({"voice_id": voice, "text": text, "language": lang});
    if model == "holos" {
        params["exact_stress"] = json!(true);
    } else {
        params["model"] = json!(model);
    }
    let reply = engine.call("tts.generate", params, 5 * MINUTE)?;
    if reply["model"] != model {
        bail!("spoken by {} instead", reply["model"]);
    }
    let job = reply["job"].as_str().context("tts.generate gave no job")?.to_owned();
    let done = engine.job_event(&job, &["tts.done", "tts.error"], 60 * MINUTE)?;
    let data = &done["data"];
    if done["event"] != "tts.done" {
        bail!("{}: {}", data["code"].as_str().unwrap_or("error"), data["message"]);
    }
    let (elapsed, duration) = (data["elapsed_s"].as_f64().unwrap_or(0.0), data["duration_s"].as_f64().unwrap_or(0.0));
    let timing = format!("{elapsed:.0} s for {duration:.1} s of speech");

    let path = data["path"].as_str().context("tts.done gave no path")?;
    let reply = engine.call("redub.transcribe", json!({"path": path, "language": lang}), 5 * MINUTE)?;
    let job = reply["job"].as_str().context("redub.transcribe gave no job")?.to_owned();
    let transcript = engine.job_event(&job, &["redub.transcript", "redub.error"], 30 * MINUTE)?;
    if transcript["event"] != "redub.transcript" {
        bail!("Whisper: {}", transcript["data"]["message"]);
    }
    let heard = heard_text(&transcript["data"]);
    let wer = score::wer(text, &heard);
    if wer > MAX_WER {
        return Ok((Outcome::Fail, format!("WER {wer:.2}, Whisper heard \"{heard}\"; {timing}")));
    }
    Ok((Outcome::Pass, format!("WER {wer:.2}; {timing}")))
}

fn heard_text(transcript: &Value) -> String {
    let segments = transcript["segments"].as_array().into_iter().flatten();
    segments.filter_map(|s| s["text"].as_str()).map(str::trim).collect::<Vec<_>>().join(" ")
}
