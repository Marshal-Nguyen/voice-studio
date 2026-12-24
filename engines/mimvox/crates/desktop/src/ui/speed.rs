use super::book::fmt_len;
use super::onboarding::DeviceInfo;
use crate::i18n::tf;

/// Seconds of work for one second of speech.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Rate {
    Measured(f32),
    Guess { lo: f32, hi: f32 },
}

// Book on an RTX 4070, OmniVoice with RVC: 0.11-0.19 at 32 steps, about half at 16 (docs/performance.md).
const CUDA_BEST: f32 = 0.15;
const CUDA_FAST: f32 = 0.08;
// The processor, same document: 22-90 at 32 steps, 14-29 at 16.
const CPU_BEST: (f32, f32) = (20.0, 90.0);
const CPU_FAST: (f32, f32) = (12.0, 30.0);

/// How much slower than an RTX 4070 a card is. Only the 4070 and the RX 9070 XT are measured: the rest are rough
/// ratios, replaced by the first timed job.
fn card_factor(vendor: &str, name: &str) -> Option<f32> {
    let n: u32 =
        name.split(|c: char| !c.is_ascii_digit()).find(|part| part.len() == 4).and_then(|part| part.parse().ok())?;
    let class = match n % 100 {
        90 => 0.55,
        80 => 0.7,
        70 => 1.0,
        60 => 1.45,
        50 => 2.2,
        _ => return None,
    };
    let generation = match (vendor, n / 100) {
        ("nvidia", 50) => 0.8,
        ("nvidia", 40) | ("amd", 90) => 1.0,
        ("nvidia", 30) => 1.25,
        ("nvidia", 20) => 1.7,
        ("nvidia", 10 | 16) => 2.5,
        _ => return None,
    };
    Some(class * generation)
}

pub fn guess(d: &DeviceInfo, fast: bool) -> Option<Rate> {
    let (lo, hi) = match d.backend.as_deref()? {
        "cuda" => {
            let base = if fast { CUDA_FAST } else { CUDA_BEST };
            match card_factor(d.vendor.as_deref().unwrap_or(""), d.name.as_deref().unwrap_or("")) {
                Some(f) => (base * f * 0.7, base * f * 1.6),
                None => (base * 0.5, base * 3.0),
            }
        }
        "cpu" => {
            if fast {
                CPU_FAST
            } else {
                CPU_BEST
            }
        }
        _ => return None,
    };
    Some(Rate::Guess { lo, hi })
}

pub fn rate(measured: Option<f32>, device: Option<&DeviceInfo>, fast: bool) -> Option<Rate> {
    measured.filter(|r| *r > 0.0).map(Rate::Measured).or_else(|| device.and_then(|d| guess(d, fast)))
}

impl Rate {
    /// "~35 min", or "~25 min – 1 h 15 min" for a guess.
    pub fn label(self, audio_s: f32) -> String {
        match self {
            Rate::Measured(r) => format!("~{}", fmt_round(audio_s * r)),
            Rate::Guess { lo, hi } => {
                let (a, b) = (round_down(audio_s * lo), round_up(audio_s * hi));
                if fmt_round(a) == fmt_round(b) {
                    format!("~{}", fmt_round(a))
                } else {
                    format!("~{} – {}", fmt_round(a), fmt_round(b))
                }
            }
        }
    }
}

fn fmt_round(secs: f32) -> String {
    let t = secs.round() as u64;
    if t >= 3600 && t % 3600 < 60 {
        super::book::unbroken(tf("book.len_whole_hours", &[("h", &(t / 3600))]))
    } else {
        fmt_len(secs)
    }
}

fn step(secs: f32) -> f32 {
    if secs < 120.0 {
        10.0
    } else if secs < 3600.0 {
        300.0
    } else {
        900.0
    }
}

/// A guess is not known to the quarter hour: half hours up to three hours, whole hours above.
fn coarse(secs: f32) -> f32 {
    if secs < 3600.0 {
        step(secs)
    } else if secs < 3.0 * 3600.0 {
        1800.0
    } else {
        3600.0
    }
}

fn round_down(secs: f32) -> f32 {
    let s = coarse(secs);
    ((secs / s).floor() * s).max(s)
}

fn round_up(secs: f32) -> f32 {
    let s = coarse(secs);
    (secs / s).ceil() * s
}

#[cfg(test)]
mod tests {
    use super::*;

    fn device(backend: &str, vendor: &str, name: &str) -> DeviceInfo {
        DeviceInfo {
            backend: Some(backend.into()),
            name: Some(name.into()),
            vram_gb: Some(12.0),
            version: None,
            vendor: Some(vendor.into()),
            cpu_fallback: Vec::new(),
        }
    }

    fn typical(d: &DeviceInfo) -> f32 {
        let Some(Rate::Guess { lo, hi }) = guess(d, false) else { panic!("a guess") };
        (lo * hi).sqrt()
    }

    #[test]
    fn a_faster_card_gets_a_shorter_guess() {
        let rtx = |name| typical(&device("cuda", "nvidia", name));
        assert!(rtx("NVIDIA GeForce RTX 4090") < rtx("NVIDIA GeForce RTX 4070 Ti SUPER"));
        assert!(rtx("NVIDIA GeForce RTX 4070") < rtx("NVIDIA GeForce RTX 3060"));
        assert!(rtx("NVIDIA GeForce RTX 3060") < rtx("NVIDIA GeForce GTX 1650"));
    }

    #[test]
    fn the_measured_cards_sit_inside_their_guess() {
        for (vendor, name, measured) in
            [("nvidia", "NVIDIA GeForce RTX 4070", 0.13), ("amd", "AMD Radeon RX 9070 XT", 0.14)]
        {
            let Some(Rate::Guess { lo, hi }) = guess(&device("cuda", vendor, name), false) else { panic!("{name}") };
            assert!(lo < measured && measured < hi, "{name}: {lo}..{hi}");
        }
    }

    #[test]
    fn an_unknown_card_gets_a_wider_guess_and_an_apple_gpu_none() {
        let Some(Rate::Guess { lo, hi }) = guess(&device("cuda", "nvidia", "NVIDIA RTX A4000"), false) else {
            panic!("no guess")
        };
        assert!(hi / lo > 4.0);
        assert_eq!(guess(&device("mps", "", "Apple M2"), false), None);
        assert!(typical(&device("cpu", "", "")) > 10.0);
    }

    #[test]
    fn a_measurement_wins_over_the_guess() {
        let d = device("cuda", "nvidia", "NVIDIA GeForce RTX 4070");
        assert_eq!(rate(Some(0.2), Some(&d), false), Some(Rate::Measured(0.2)));
        assert!(matches!(rate(None, Some(&d), false), Some(Rate::Guess { .. })));
        assert_eq!(rate(None, None, false), None);
    }

    #[test]
    fn a_guess_is_shown_as_a_rounded_range() {
        crate::i18n::set_for_thread(crate::i18n::Lang::En);
        assert_eq!(Rate::Measured(0.1).label(20_160.0), "~34\u{a0}min");
        assert_eq!(Rate::Guess { lo: 0.1, hi: 0.24 }.label(20_160.0), "~30\u{a0}min – 1\u{a0}h\u{a0}30\u{a0}min");
        assert_eq!(Rate::Guess { lo: 0.1, hi: 0.1 }.label(6000.0), "~10\u{a0}min");
        assert_eq!(Rate::Guess { lo: 0.7, hi: 1.1 }.label(20_000.0), "~3\u{a0}h – 7\u{a0}h");
        assert_eq!(Rate::Measured(0.72).label(20_000.0), "~4\u{a0}h");
    }
}
