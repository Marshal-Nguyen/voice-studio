use anyhow::{Context, Result, anyhow, bail};
use serde_json::{Value, json};
use std::collections::VecDeque;
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdin};
use std::sync::mpsc::{Receiver, RecvTimeoutError, channel};
use std::time::{Duration, Instant};

/// The engine's JSON lines protocol (docs/protocol) over the stdin and stdout of a process.
pub struct Engine {
    child: Child,
    stdin: Option<ChildStdin>,
    lines: Receiver<Value>,
    unclaimed: VecDeque<Value>,
    next_id: u64,
}

impl Engine {
    pub fn new(mut child: Child) -> Self {
        let stdout = child.stdout.take().expect("piped stdout");
        let stdin = child.stdin.take();
        let (tx, lines) = channel();
        std::thread::spawn(move || {
            for line in BufReader::new(stdout).lines() {
                let Ok(line) = line else { break };
                if let Ok(value) = serde_json::from_str::<Value>(line.trim())
                    && tx.send(value).is_err()
                {
                    break;
                }
            }
        });
        Self { child, stdin, lines, unclaimed: VecDeque::new(), next_id: 1 }
    }

    pub fn wait_for(&mut self, timeout: Duration, mut wanted: impl FnMut(&Value) -> bool) -> Result<Value> {
        if let Some(i) = self.unclaimed.iter().position(&mut wanted) {
            return Ok(self.unclaimed.remove(i).expect("position is in range"));
        }
        let deadline = Instant::now() + timeout;
        loop {
            match self.lines.recv_timeout(deadline.saturating_duration_since(Instant::now())) {
                Ok(value) if wanted(&value) => return Ok(value),
                Ok(value) => self.unclaimed.push_back(value),
                Err(RecvTimeoutError::Timeout) => bail!("no answer within {} min", timeout.as_secs() / 60),
                Err(RecvTimeoutError::Disconnected) => bail!("the engine exited"),
            }
        }
    }

    pub fn event(&mut self, names: &[&str], timeout: Duration) -> Result<Value> {
        self.wait_for(timeout, |v| v["event"].as_str().is_some_and(|e| names.contains(&e)))
    }

    /// The first of `names` (or `job.error`) that reports on `job`.
    pub fn job_event(&mut self, job: &str, names: &[&str], timeout: Duration) -> Result<Value> {
        self.wait_for(timeout, |v| {
            v["job"].as_str() == Some(job)
                && v["event"].as_str().is_some_and(|e| e == "job.error" || names.contains(&e))
        })
    }

    pub fn call(&mut self, method: &str, params: Value, timeout: Duration) -> Result<Value> {
        let id = format!("rc-{}", self.next_id);
        self.next_id += 1;
        let line = json!({"id": id, "method": method, "params": params}).to_string() + "\n";
        let stdin = self.stdin.as_mut().ok_or_else(|| anyhow!("the engine's input is closed"))?;
        stdin.write_all(line.as_bytes()).and_then(|()| stdin.flush()).context("writing to the engine")?;
        let reply = self.wait_for(timeout, |v| v["id"].as_str() == Some(id.as_str()))?;
        match reply.get("error") {
            Some(error) => bail!("{}: {}", error["code"].as_str().unwrap_or("error"), error["message"]),
            None => Ok(reply["result"].clone()),
        }
    }

    pub fn shutdown(mut self) {
        let _ = self.call("shutdown", json!({}), Duration::from_secs(30));
        drop(self.stdin.take());
        let _ = self.wait_for(Duration::from_secs(30), |_| false);
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}
