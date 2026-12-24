use std::fs::File;
use std::io::BufWriter;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use anyhow::{Context, Result, bail, ensure};
use image::codecs::png::{CompressionType, FilterType as PngFilter, PngEncoder};
use image::imageops::{self, FilterType};
use image::{ImageEncoder, RgbImage, RgbaImage};

/// docs/screenshots file -> scene.
const SHOTS: &[(&str, &str)] = &[
    ("book", "book_generating"),
    ("record", "record_recording"),
    ("redub", "redub_dub_done_video"),
    ("speak", "speak_done"),
    ("train", "train-running"),
    ("usage-train", "train-running"),
    ("usage-export", "speak_export_menu"),
    ("usage-onboarding", "onboarding-setup"),
    ("usage-player", "player_playing"),
    ("usage-record-drop", "record_import_drop"),
    ("usage-record-files", "record_files_ask"),
    ("usage-record-issues", "record_saved_issues"),
    ("usage-record-mic", "record_mic_open"),
    ("usage-record-own-text", "record_own_text"),
    ("usage-record-picker", "record_picker"),
    ("usage-redub-done", "redub_dub_done"),
    ("usage-redub-output", "redub_dub_timing_video"),
    ("usage-redub-review", "redub_dub_review"),
    ("usage-settings-api", "settings_api_on"),
    ("usage-speak-models", "speak_model_menu"),
    ("usage-speak", "speak_language_uk"),
    ("usage-updates", "updates_docs"),
    ("usage-voices-languages", "voices_reference_langs"),
    ("usage-voices-media", "voices-media-done"),
    ("usage-voices-reference", "voices-reference-choose"),
    ("usage-voices", "voices-list"),
    ("voices", "voices-list"),
    ("design", "design-omnivoice"),
    ("settings", "settings_modules"),
    ("book-voices", "book_cast_found"),
    ("redub-subtitles", "redub_subtitles_photos"),
    ("usage-export-video", "redub_export_video"),
];

const GIF: &[&str] = &[
    "onboarding-setup",
    "record_picker",
    "record_recording",
    "train-running",
    "player_generating",
    "speak_done",
    "book_generating",
    "redub_dub_done_video",
    "design-omnivoice",
];

/// Folders whose change since the last release shows on the screenshots.
pub const UI: &[&str] =
    &["crates/desktop/src/ui", "crates/desktop/locales", "crates/desktop/assets", "crates/desktop/vendor"];

const SIZE: &str = "1320x820";
const GIF_SIZE: (u32, u32) = (1100, 683);
// in units of 10 ms
const HOLD: u16 = 208;
const FADE: u16 = 8;

struct Renderer {
    app: PathBuf,
    data: PathBuf,
    work: PathBuf,
}

impl Renderer {
    fn snap(&self, scene: &str, size: &str) -> Result<RgbaImage> {
        let out = self.work.join(format!("{scene}-{size}.png"));
        if !out.exists() {
            let status = Command::new(&self.app)
                .args(["--scene", scene, "--snap"])
                .arg(&out)
                .args(["--size", size])
                .env("MIMVOX_DATA", &self.data)
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .status()
                .with_context(|| format!("start {}", self.app.display()))?;
            ensure!(status.success(), "scene {scene} could not be rendered ({status})");
        }
        Ok(image::open(&out).with_context(|| out.display().to_string())?.to_rgba8())
    }
}

/// Renders every docs screenshot and docs/media/demo.gif with the release build in `target/release`.
pub fn render(repo: &Path) -> Result<()> {
    let target = std::env::var_os("CARGO_TARGET_DIR").map_or_else(|| repo.join("target"), PathBuf::from);
    let app = target.join("release").join(if cfg!(windows) { "mimvox.exe" } else { "mimvox" });
    let work = target.join("xtask-shots");
    if work.exists() {
        std::fs::remove_dir_all(&work)?;
    }
    let data = work.join("data");
    std::fs::create_dir_all(&data)?;
    // Scenes read the installed runtime.toml; a copy keeps the real data folder untouched.
    if let Some(runtime) =
        mimvox_engine_client::default_data_dir()?.map(|d| d.join("runtime.toml")).filter(|p| p.is_file())
    {
        std::fs::copy(&runtime, data.join("runtime.toml"))?;
    }
    let r = Renderer { app, data, work };

    let listed = Command::new(&r.app).arg("--list-scenes").env("MIMVOX_DATA", &r.data).output()?;
    let known = String::from_utf8_lossy(&listed.stdout);
    let known: Vec<&str> = known.split_whitespace().collect();
    let missing: Vec<&str> = SHOTS
        .iter()
        .map(|s| s.1)
        .chain(GIF.iter().copied())
        .chain(["design-keep"])
        .filter(|s| !known.contains(s))
        .collect();
    if !missing.is_empty() {
        bail!("scenes not found: {}", missing.join(", "));
    }

    let shots = repo.join("docs/screenshots");
    for (name, scene) in SHOTS {
        let im = r.snap(scene, SIZE)?;
        ensure!(im.dimensions() == (2640, 1640), "{scene} is {:?}", im.dimensions());
        save_png(&im, &shots.join(format!("{name}.png")))?;
    }
    let tall = r.snap("design-keep", "1320x1560")?;
    let mut takes = RgbaImage::new(2640, 1640);
    imageops::replace(&mut takes, &imageops::crop_imm(&tall, 0, 0, 2640, 110).to_image(), 0, 0);
    imageops::replace(&mut takes, &imageops::crop_imm(&tall, 0, tall.height() - 1530, 2640, 1530).to_image(), 0, 110);
    save_png(&takes, &shots.join("design-takes.png"))?;

    let frames: Vec<RgbImage> = GIF
        .iter()
        .map(|s| Ok(imageops::resize(&r.snap(s, SIZE)?, GIF_SIZE.0, GIF_SIZE.1, FilterType::Lanczos3)))
        .map(|f: Result<RgbaImage>| f.map(|f| image::DynamicImage::ImageRgba8(f).to_rgb8()))
        .collect::<Result<_>>()?;
    write_gif(&frames, &repo.join("docs/media/demo.gif"))
}

fn save_png(im: &RgbaImage, path: &Path) -> Result<()> {
    let file = BufWriter::new(File::create(path).with_context(|| path.display().to_string())?);
    let rgb = image::DynamicImage::ImageRgba8(im.clone()).to_rgb8();
    PngEncoder::new_with_quality(file, CompressionType::Best, PngFilter::Adaptive).write_image(
        rgb.as_raw(),
        rgb.width(),
        rgb.height(),
        image::ExtendedColorType::Rgb8,
    )?;
    Ok(())
}

fn blend(a: &RgbImage, b: &RgbImage, t: f32) -> RgbImage {
    RgbImage::from_fn(a.width(), a.height(), |x, y| {
        let (p, q) = (a.get_pixel(x, y).0, b.get_pixel(x, y).0);
        image::Rgb(std::array::from_fn(|i| (f32::from(p[i]) * (1.0 - t) + f32::from(q[i]) * t).round() as u8))
    })
}

/// Every frame held, then three crossfade frames into the next, looping; one palette for all frames.
fn write_gif(frames: &[RgbImage], path: &Path) -> Result<()> {
    let mut sample = Vec::new();
    for f in frames {
        sample.extend(f.pixels().flat_map(|p| [p[0], p[1], p[2], 255]));
    }
    let quant = color_quant::NeuQuant::new(10, 256, &sample);
    let palette = quant.color_map_rgb();
    let (w, h) = GIF_SIZE;
    let file = BufWriter::new(File::create(path)?);
    let mut encoder = gif::Encoder::new(file, w as u16, h as u16, &palette)?;
    encoder.set_repeat(gif::Repeat::Infinite)?;
    let mut put = |im: &RgbImage, delay: u16| -> Result<()> {
        // Six bits a channel: 4.9 MB instead of 7 MB with no visible banding; five bits band the background (measured).
        let indices: Vec<u8> =
            im.pixels().map(|p| quant.index_of(&[p[0] & 0xFC, p[1] & 0xFC, p[2] & 0xFC, 255]) as u8).collect();
        let frame =
            gif::Frame { width: w as u16, height: h as u16, delay, buffer: indices.into(), ..Default::default() };
        encoder.write_frame(&frame)?;
        Ok(())
    };
    for (i, f) in frames.iter().enumerate() {
        let next = &frames[(i + 1) % frames.len()];
        put(f, HOLD)?;
        for t in [0.25, 0.5, 0.75] {
            put(&blend(f, next, t), FADE)?;
        }
    }
    Ok(())
}
