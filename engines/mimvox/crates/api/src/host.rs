use std::net::{IpAddr, SocketAddr};
use std::sync::Arc;
use std::time::Duration;
use std::{fmt, io};

use tokio::net::{TcpListener, TcpStream};
use tokio::runtime::Handle;
use tokio::sync::{mpsc, oneshot};
use tokio_util::sync::CancellationToken;

use crate::{ApiConfig, Hub};

/// How long a restart waits for the old listener to close before binding again.
const CLOSE_WAIT: Duration = Duration::from_secs(5);

pub struct Listen {
    pub addr: SocketAddr,
    pub config: ApiConfig,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum HostStatus {
    Off,
    Listening(SocketAddr),
    Failed(HostError),
}

/// A kind, not a sentence: the app says it in its own language.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum HostError {
    PortInUse(u16),
    PortDenied(u16),
    PortUnusable(u16),
    NoSuchAddress(IpAddr),
    NoToken(String),
}

impl fmt::Display for HostError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::PortInUse(port) => write!(f, "Port {port} is already in use by another program."),
            Self::PortDenied(port) => write!(f, "No permission to use port {port}."),
            Self::PortUnusable(port) => write!(f, "Port {port} cannot be used on this computer. Choose another port."),
            Self::NoSuchAddress(ip) => write!(f, "The address {ip} is not available on this computer."),
            Self::NoToken(why) => f.write_str(why),
        }
    }
}

/// The API served beside another user of the hub's engine (the app): listeners come and go on [`Host::apply`], one
/// at a time and in order; each outcome goes to `report`. Dropping the host closes the listener.
pub struct Host {
    tx: mpsc::UnboundedSender<Option<Listen>>,
}

impl Host {
    pub fn start(rt: &Handle, hub: Hub, report: impl Fn(HostStatus) + Send + Sync + 'static) -> Self {
        let (tx, rx) = mpsc::unbounded_channel();
        rt.spawn(control(hub, rx, Arc::new(report)));
        Self { tx }
    }

    /// `None` stops listening; a new `Listen` replaces the listener (open `/events` streams end).
    pub fn apply(&self, want: Option<Listen>) {
        let _ = self.tx.send(want);
    }
}

struct Running {
    stop: CancellationToken,
    closed: oneshot::Receiver<()>,
}

impl Running {
    async fn stop(self) {
        self.stop.cancel();
        let _ = tokio::time::timeout(CLOSE_WAIT, self.closed).await;
    }
}

async fn control(
    hub: Hub,
    mut rx: mpsc::UnboundedReceiver<Option<Listen>>,
    report: Arc<dyn Fn(HostStatus) + Send + Sync>,
) {
    let mut current: Option<Running> = None;
    while let Some(mut want) = rx.recv().await {
        while let Ok(newer) = rx.try_recv() {
            want = newer;
        }
        if let Some(run) = current.take() {
            run.stop().await;
        }
        let Some(listen) = want else {
            report(HostStatus::Off);
            continue;
        };
        match serve(&hub, listen).await {
            Ok((run, addr)) => {
                current = Some(run);
                report(HostStatus::Listening(addr));
            }
            Err(e) => report(HostStatus::Failed(e)),
        }
    }
    if let Some(run) = current.take() {
        run.stop().await;
    }
}

async fn serve(hub: &Hub, mut listen: Listen) -> Result<(Running, SocketAddr), HostError> {
    crate::check_bind(listen.addr, listen.config.token.as_deref()).map_err(|e| HostError::NoToken(e.to_string()))?;
    if !listen.addr.ip().is_loopback() {
        listen.config.sandbox_rpc = true;
    }
    let listener = TcpListener::bind(listen.addr).await.map_err(|e| bind_error(listen.addr, &e))?;
    let addr = listener.local_addr().map_err(|e| bind_error(listen.addr, &e))?;
    let stop = CancellationToken::new();
    let (closed_tx, closed) = oneshot::channel();
    let listener = Closing { inner: listener, _closed: closed_tx };
    let app = crate::router(hub.clone(), listen.config, stop.clone());
    tokio::spawn(axum::serve(listener, app).with_graceful_shutdown(stop.clone().cancelled_owned()).into_future());
    Ok((Running { stop, closed }, addr))
}

fn bind_error(addr: SocketAddr, e: &io::Error) -> HostError {
    let port = addr.port();
    match e.kind() {
        io::ErrorKind::AddrInUse => HostError::PortInUse(port),
        io::ErrorKind::PermissionDenied => HostError::PortDenied(port),
        io::ErrorKind::AddrNotAvailable => HostError::NoSuchAddress(addr.ip()),
        _ => {
            eprintln!("mimvox: cannot listen on {addr}: {e}");
            HostError::PortUnusable(port)
        }
    }
}

/// axum drops the listener as soon as a graceful shutdown starts; its sender going with it says the port is free.
struct Closing {
    inner: TcpListener,
    _closed: oneshot::Sender<()>,
}

impl axum::serve::Listener for Closing {
    type Io = TcpStream;
    type Addr = SocketAddr;

    async fn accept(&mut self) -> (Self::Io, Self::Addr) {
        axum::serve::Listener::accept(&mut self.inner).await
    }

    fn local_addr(&self) -> io::Result<Self::Addr> {
        self.inner.local_addr()
    }
}
