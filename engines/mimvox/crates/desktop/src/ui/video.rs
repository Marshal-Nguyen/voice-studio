//! The picture of a video while its sound plays in the player bar: ffmpeg decodes small frames in step with the
//! player's clock, so the sound stays the player's own.

use std::io::Read;
use std::path::{Path, PathBuf};

use crate::engine::path::{FullPath, PathArgs};
use std::process::{Child, Stdio};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::Duration;

/// The frame size: small in the player bar, larger over the screen.
pub const SMALL: (u32, u32) = (320, 180);
pub const BIG: (u32, u32) = (1280, 720);
const FPS: f32 = 25.0;

struct Viewer {
    path: PathBuf,
    track: u64,
    size: (u32, u32),
    pixels: rune::Pixels,
    stop: Arc<AtomicBool>,
    shown: Arc<AtomicBool>,
    /// The player bar's own position, for when the player reports none (a finished track).
    at: Arc<AtomicU32>,
}

static VIEWER: Mutex<Option<Viewer>> = Mutex::new(None);

pub struct Want<'a> {
    pub path: &'a Path,
    pub track: u64,
    pub size: (u32, u32),
    pub at: f32,
    /// Hidden, the decoder stops but the last frame stays, so showing it again is instant.
    pub shown: bool,
}

/// Shows the picture of `want` and stops what showed before.
pub fn follow(want: Option<Want>) {
    let mut viewer = VIEWER.lock().unwrap_or_else(|e| e.into_inner());
    let same = |v: &Viewer, w: &Want| v.path == w.path && v.track == w.track;
    if let (Some(v), Some(w)) = (viewer.as_ref(), want.as_ref())
        && same(v, w)
        && (v.size == w.size || !w.shown)
    {
        v.shown.store(w.shown, Relaxed);
        v.at.store(w.at.to_bits(), Relaxed);
        return;
    }
    // A new size keeps showing the old frames until the first new one is ready.
    let pixels = viewer.as_ref().filter(|v| want.as_ref().is_some_and(|w| same(v, w))).map(|v| v.pixels.clone());
    if let Some(old) = viewer.take() {
        old.stop.store(true, Relaxed);
    }
    let Some(w) = want.filter(|w| w.shown || pixels.is_some()) else { return };
    let pixels = pixels.unwrap_or_default();
    let (stop, shown, at) = (
        Arc::new(AtomicBool::new(false)),
        Arc::new(AtomicBool::new(w.shown)),
        Arc::new(AtomicU32::new(w.at.to_bits())),
    );
    let (p, px, st, sh, a) = (w.path.to_path_buf(), pixels.clone(), stop.clone(), shown.clone(), at.clone());
    let (track, size) = (w.track, w.size);
    std::thread::spawn(move || {
        if let Ok(p) = FullPath::full(p) {
            run(&p, track, size, &px, &st, &sh, &a);
        }
    });
    *viewer = Some(Viewer { path: w.path.to_path_buf(), track, size, pixels, stop, shown, at });
}

/// Scenes: a still test picture for `path`, with no decoder.
pub fn still(path: &Path, track: u64) {
    let (w, h) = BIG;
    let mut frame = Vec::with_capacity((w * h * 4) as usize);
    for y in 0..h {
        for x in 0..w {
            let band = (x * 7 / w) as usize;
            let [r, g, b] = [
                [200, 200, 200],
                [200, 200, 40],
                [40, 200, 200],
                [40, 200, 40],
                [200, 40, 200],
                [200, 40, 40],
                [40, 40, 200],
            ][band];
            let shade = if y > h * 3 / 4 { 60 } else { 255 };
            frame.extend([(r * shade / 255) as u8, (g * shade / 255) as u8, (b * shade / 255) as u8, 255]);
        }
    }
    let pixels = rune::Pixels::default();
    pixels.set(w, h, frame);
    let stop = Arc::new(AtomicBool::new(true));
    *VIEWER.lock().unwrap_or_else(|e| e.into_inner()) = Some(Viewer {
        path: path.to_path_buf(),
        track,
        size: BIG,
        pixels,
        stop,
        shown: Arc::new(AtomicBool::new(false)),
        at: Arc::new(AtomicU32::new(0)),
    });
}

/// The frame shown now, while a video plays.
pub fn pixels() -> Option<rune::Pixels> {
    VIEWER.lock().unwrap_or_else(|e| e.into_inner()).as_ref().map(|v| v.pixels.clone())
}

/// `seek`: ffmpeg's input options for where to start.
fn spawn(path: &FullPath, seek: &[&str], (w, h): (u32, u32)) -> Option<Child> {
    let fit = format!(
        "fps={FPS},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,format=rgba"
    );
    super::ffmpeg::command()?
        .args(["-v", "error"])
        .args(seek)
        .args(["-i"])
        .path_arg(path)
        .map_err(super::ffmpeg::logged)
        .ok()?
        .args(["-an", "-sn", "-vf", &fit, "-f", "rawvideo", "-"])
        .stdout(Stdio::piped())
        .spawn()
        .ok()
}

/// The video's last frame: a finished track asks for a time past it, where ffmpeg has none.
fn last_frame(path: &FullPath, (w, h): (u32, u32)) -> Option<Vec<u8>> {
    let mut child = Some(spawn(path, &["-sseof", "-1"], (w, h))?);
    let (mut last, mut frame) = (None, vec![0u8; (w * h * 4) as usize]);
    while child.as_mut().and_then(|c| c.stdout.as_mut()).is_some_and(|out| out.read_exact(&mut frame).is_ok()) {
        last = Some(frame.clone());
    }
    end(&mut child);
    last
}

fn end(child: &mut Option<Child>) {
    if let Some(mut c) = child.take() {
        let _ = c.kill();
        let _ = c.wait();
    }
}

fn run(
    path: &FullPath,
    track: u64,
    (w, h): (u32, u32),
    pixels: &rune::Pixels,
    stop: &AtomicBool,
    shown: &AtomicBool,
    at: &AtomicU32,
) {
    let size = (w * h * 4) as usize;
    let (mut child, mut next, mut ended, mut drawn) = (None::<Child>, 0.0_f32, false, false);
    while !stop.load(Relaxed) {
        if !shown.load(Relaxed) {
            end(&mut child);
            std::thread::sleep(Duration::from_millis(40));
            continue;
        }
        let t = super::playbar::position(track).unwrap_or_else(|| f32::from_bits(at.load(Relaxed)));
        // A seek: start again from there (forward only while frames are left).
        let jumped = t < next - 0.3 || (!ended && t > next + 1.0);
        if (child.is_none() && !ended) || jumped {
            end(&mut child);
            child = spawn(path, &["-ss", &format!("{:.3}", t.max(0.0))], (w, h));
            (next, ended, drawn) = (t, child.is_none(), false);
        }
        if ended || next > t + 0.01 {
            let wait = if ended { 0.04 } else { (next - t).clamp(0.005, 0.03) };
            std::thread::sleep(Duration::from_secs_f32(wait));
            continue;
        }
        let mut frame = vec![0u8; size];
        match child.as_mut().and_then(|c| c.stdout.as_mut()).map(|out| out.read_exact(&mut frame)) {
            Some(Ok(())) => {
                next += 1.0 / FPS;
                if next > t - 0.1 {
                    pixels.set(w, h, frame);
                    drawn = true;
                }
            }
            _ => {
                ended = true;
                if !drawn && let Some(frame) = last_frame(path, (w, h)) {
                    pixels.set(w, h, frame);
                }
                drawn = true;
            }
        }
    }
    end(&mut child);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_hidden_picture_keeps_its_last_frame() {
        let path = Path::new("/nonexistent/clip.mp4");
        let want = |size, shown| Some(Want { path, track: 7, size, at: 0.0, shown });
        follow(want(BIG, false));
        assert!(pixels().is_none(), "never shown: nothing decodes");
        follow(want(BIG, true));
        let frame = pixels().unwrap();
        frame.set(1, 1, vec![9, 9, 9, 255]);
        follow(want(SMALL, false));
        assert_eq!(pixels().unwrap().size(), (1, 1), "hidden, even at another size, it keeps the frame");
        follow(want(BIG, true));
        assert_eq!(pixels().unwrap().size(), (1, 1));
        follow(None);
        assert!(pixels().is_none());
    }

    #[test]
    fn frames_come_at_the_asked_time_in_the_panel_size() {
        let Some(mut make) = super::super::ffmpeg::command() else { return };
        let dir = std::env::temp_dir().join(format!("mimvox-video-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let clip = FullPath::full(dir.join("clip.mkv")).unwrap();
        let ok = make
            .args(["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x240:r=25:d=2", "-c:v", "ffv1"])
            .arg(&clip)
            .status()
            .unwrap()
            .success();
        assert!(ok);
        let last = last_frame(&clip, SMALL).unwrap();
        assert_eq!(last.len(), (SMALL.0 * SMALL.1 * 4) as usize);
        let mut child = spawn(&clip, &["-ss", "1.000"], SMALL).unwrap();
        let mut frame = vec![0u8; (SMALL.0 * SMALL.1 * 4) as usize];
        child.stdout.as_mut().unwrap().read_exact(&mut frame).unwrap();
        assert!(frame.chunks(4).any(|px| px[..3] != [0, 0, 0]));
        assert_eq!(frame[..4], [0, 0, 0, 255], "pillarboxed: a 4:3 picture leaves black at the sides");
        end(&mut Some(child));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
