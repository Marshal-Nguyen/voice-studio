use rune::{Align, Color, El, ScrollSpec, Side, TextEdit, col, el, row, text};

use crate::engine::protocol::SpeechLanguage;
use crate::i18n::{t, tf};
use crate::state::AppState;
use crate::ui::components::{dropdown_chip, glass_edge, icon_el, icons};
use crate::ui::theme::{Palette, motion, radius, ty};
use crate::ui::voices::kit;

/// The engine's list (OmniVoice languages with ~100 h of training data or more): code, native, common.
const BUILTIN: &[(&str, &str, bool)] = &[
    ("en", "English", true),
    ("uk", "Українська", true),
    ("de", "Deutsch", true),
    ("fr", "Français", true),
    ("es", "Español", true),
    ("pl", "Polski", true),
    ("ro", "Română", true),
    ("it", "Italiano", true),
    ("pt", "Português", true),
    ("cs", "Čeština", true),
    ("ru", "Русский", true),
    ("ar", "العربية", false),
    ("as", "অসমীয়া", false),
    ("ba", "Башҡортса", false),
    ("eu", "Euskara", false),
    ("be", "Беларуская", false),
    ("bn", "বাংলা", false),
    ("bs", "Bosanski", false),
    ("bg", "Български", false),
    ("yue", "粵語", false),
    ("ca", "Català", false),
    ("zh", "中文", false),
    ("hr", "Hrvatski", false),
    ("da", "Dansk", false),
    ("nl", "Nederlands", false),
    ("et", "Eesti", false),
    ("fi", "Suomi", false),
    ("gl", "Galego", false),
    ("ka", "ქართული", false),
    ("el", "Ελληνικά", false),
    ("gu", "ગુજરાતી", false),
    ("hi", "हिन्दी", false),
    ("hu", "Magyar", false),
    ("is", "Íslenska", false),
    ("id", "Bahasa Indonesia", false),
    ("ja", "日本語", false),
    ("kn", "ಕನ್ನಡ", false),
    ("kk", "Қазақ тілі", false),
    ("ko", "한국어", false),
    ("lv", "Latviešu", false),
    ("lt", "Lietuvių", false),
    ("mk", "Македонски", false),
    ("ml", "മലയാളം", false),
    ("mt", "Malti", false),
    ("mr", "मराठी", false),
    ("mn", "Монгол", false),
    ("ne", "नेपाली", false),
    ("no", "Norsk", false),
    ("or", "ଓଡ଼ିଆ", false),
    ("fa", "فارسی", false),
    ("pa", "ਪੰਜਾਬੀ", false),
    ("sr", "Српски", false),
    ("sk", "Slovenčina", false),
    ("sl", "Slovenščina", false),
    ("sw", "Kiswahili", false),
    ("sv", "Svenska", false),
    ("ta", "தமிழ்", false),
    ("te", "తెలుగు", false),
    ("th", "ไทย", false),
    ("tr", "Türkçe", false),
    ("ur", "اردو", false),
    ("uz", "Oʻzbek", false),
    ("vi", "Tiếng Việt", false),
    ("cy", "Cymraeg", false),
];

/// The name in the app's language of a language the speech model speaks, or Whisper may report.
fn known(code: &str) -> Option<String> {
    Some(match code {
        "en" => t("lang.name_en"),
        "uk" => t("lang.name_uk"),
        "de" => t("lang.name_de"),
        "fr" => t("lang.name_fr"),
        "es" => t("lang.name_es"),
        "pl" => t("lang.name_pl"),
        "ro" => t("lang.name_ro"),
        "it" => t("lang.name_it"),
        "pt" => t("lang.name_pt"),
        "cs" => t("lang.name_cs"),
        "ru" => t("lang.name_ru"),
        "ar" => t("lang.name_ar"),
        "as" => t("lang.name_as"),
        "ba" => t("lang.name_ba"),
        "eu" => t("lang.name_eu"),
        "be" => t("lang.name_be"),
        "bn" => t("lang.name_bn"),
        "bs" => t("lang.name_bs"),
        "bg" => t("lang.name_bg"),
        "yue" => t("lang.name_yue"),
        "ca" => t("lang.name_ca"),
        "zh" => t("lang.name_zh"),
        "hr" => t("lang.name_hr"),
        "da" => t("lang.name_da"),
        "nl" => t("lang.name_nl"),
        "et" => t("lang.name_et"),
        "fi" => t("lang.name_fi"),
        "gl" => t("lang.name_gl"),
        "ka" => t("lang.name_ka"),
        "el" => t("lang.name_el"),
        "hi" => t("lang.name_hi"),
        "hu" => t("lang.name_hu"),
        "is" => t("lang.name_is"),
        "id" => t("lang.name_id"),
        "ja" => t("lang.name_ja"),
        "kn" => t("lang.name_kn"),
        "kk" => t("lang.name_kk"),
        "ko" => t("lang.name_ko"),
        "lv" => t("lang.name_lv"),
        "lt" => t("lang.name_lt"),
        "ml" => t("lang.name_ml"),
        "mt" => t("lang.name_mt"),
        "mr" => t("lang.name_mr"),
        "mn" => t("lang.name_mn"),
        "ne" => t("lang.name_ne"),
        "no" => t("lang.name_no"),
        "fa" => t("lang.name_fa"),
        "pa" => t("lang.name_pa"),
        "sr" => t("lang.name_sr"),
        "sk" => t("lang.name_sk"),
        "sl" => t("lang.name_sl"),
        "sw" => t("lang.name_sw"),
        "sv" => t("lang.name_sv"),
        "ta" => t("lang.name_ta"),
        "te" => t("lang.name_te"),
        "th" => t("lang.name_th"),
        "tr" => t("lang.name_tr"),
        "ur" => t("lang.name_ur"),
        "uz" => t("lang.name_uz"),
        "vi" => t("lang.name_vi"),
        "cy" => t("lang.name_cy"),
        "he" => t("lang.name_he"),
        "ms" => t("lang.name_ms"),
        "mk" => t("lang.name_mk"),
        "hy" => t("lang.name_hy"),
        "az" => t("lang.name_az"),
        "sq" => t("lang.name_sq"),
        "af" => t("lang.name_af"),
        "tl" => t("lang.name_tl"),
        "gu" => t("lang.name_gu"),
        "or" => t("lang.name_or"),
        _ => return None,
    })
}

pub fn base(code: &str) -> String {
    code.trim().split(['-', '_']).next().unwrap_or("").to_ascii_lowercase()
}

fn builtin() -> Vec<SpeechLanguage> {
    BUILTIN
        .iter()
        .map(|(c, nat, common)| SpeechLanguage {
            code: (*c).into(),
            name: name(c),
            native: (*nat).into(),
            common: *common,
        })
        .collect()
}

pub fn all(s: &AppState) -> Vec<SpeechLanguage> {
    if s.shell.languages.is_empty() { builtin() } else { s.shell.languages.clone() }
}

pub fn is_spoken(s: &AppState, code: &str) -> bool {
    let b = base(code);
    if s.shell.languages.is_empty() {
        BUILTIN.iter().any(|(c, ..)| *c == b)
    } else {
        s.shell.languages.iter().any(|l| l.code == b)
    }
}

/// An unknown code comes back upper-case.
pub fn name(code: &str) -> String {
    let b = base(code);
    if b.is_empty() {
        return String::new();
    }
    known(&b).unwrap_or_else(|| b.to_uppercase())
}

pub fn label(code: &str) -> String {
    let b = base(code);
    match BUILTIN.iter().find(|(c, ..)| *c == b) {
        Some((_, nat, _)) if drawable(nat) => (*nat).to_owned(),
        _ => capitalized(name(code)),
    }
}

/// Names are lower case where a language writes them so inside a sentence; a list or a chip starts with a capital.
fn capitalized(name: String) -> String {
    let mut chars = name.chars();
    chars.next().map_or(name.clone(), |c| c.to_uppercase().chain(chars).collect())
}

/// Noto Sans covers only Latin, Greek, Cyrillic and Vietnamese.
fn drawable(t: &str) -> bool {
    t.chars().all(|c| (c as u32) < 0x0530 || (0x1E00..=0x1EFF).contains(&(c as u32)))
}

/// The engine names languages in English.
fn own_name(l: &SpeechLanguage) -> String {
    known(&l.code).unwrap_or_else(|| l.name.clone())
}

fn display(l: &SpeechLanguage) -> String {
    if !l.native.is_empty() && drawable(&l.native) { l.native.clone() } else { capitalized(own_name(l)) }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Target {
    Speak,
    RedubFrom,
    RedubTo,
    Reference,
    MediaRef,
    Import,
    Design,
    Record,
    RecordText,
}

#[derive(Default)]
pub struct PickerState {
    pub open: Option<(Target, String)>,
    pub search: TextEdit,
}

fn open(s: &mut AppState, target: Target, anchor: &str) {
    if s.langpick.open.as_ref().is_some_and(|(t, _)| *t == target) {
        s.langpick.open = None;
        return;
    }
    let mut search = TextEdit::new("");
    search.focused = true;
    s.langpick = PickerState { open: Some((target, anchor.to_owned())), search };
}

pub(super) fn open_design(s: &mut AppState) {
    open(s, Target::Design, "design-lang");
}

fn close(s: &mut AppState) {
    s.langpick.open = None;
}

fn pick(s: &mut AppState, target: Target, code: &str) {
    close(s);
    match target {
        Target::Speak => super::speak::set_language(s, code),
        Target::RedubFrom => super::redub::set_from(s, code),
        Target::RedubTo => super::redub::set_to(s, code),
        Target::Reference => super::refclip::start_language(s, code),
        Target::MediaRef => super::refmedia::set_language(s, code),
        Target::Import => super::voiceimport::set_language(s, code),
        Target::Design => super::design::set_language(s, code),
        Target::Record => super::record::set_language(s, code),
        Target::RecordText => super::record::set_text_language(s, code),
    }
}

fn current(s: &AppState, target: Target) -> String {
    match target {
        Target::Speak => super::speak::style_language(s),
        Target::RedubFrom => s.redub.from.clone(),
        Target::RedubTo => s.redub.to.clone(),
        Target::Reference => String::new(),
        Target::MediaRef => super::refmedia::language(s),
        Target::Import => super::voiceimport::language(s),
        Target::Design => super::design::language(s),
        Target::Record => s.record.lang().to_owned(),
        Target::RecordText => s.record.own_language.clone().unwrap_or_else(|| "auto".into()),
    }
}

/// The languages with reading texts that an installed speech model speaks (all of them when none does).
pub fn record_options(s: &AppState) -> Vec<SpeechLanguage> {
    let common = all(s);
    let with_texts: Vec<SpeechLanguage> = s
        .record
        .languages
        .iter()
        .map(|l| SpeechLanguage {
            code: l.code.clone(),
            name: if l.name.is_empty() { name(&l.code) } else { l.name.clone() },
            native: l.native.clone(),
            common: common.iter().any(|c| c.code == l.code && c.common),
        })
        .collect();
    let spoken: Vec<SpeechLanguage> = with_texts.iter().filter(|l| is_spoken(s, &l.code)).cloned().collect();
    match (with_texts.is_empty(), spoken.is_empty()) {
        (true, _) => common,
        (false, true) => with_texts,
        (false, false) => spoken,
    }
}

fn options(s: &AppState, target: Target) -> Vec<SpeechLanguage> {
    let mut list = all(s);
    match target {
        Target::RedubFrom => list.insert(
            0,
            SpeechLanguage {
                code: "auto".into(),
                name: t("lang.auto_detect"),
                native: t("lang.auto_detect"),
                common: true,
            },
        ),
        Target::Record => list = record_options(s),
        Target::RecordText => {
            list = record_options(s);
            list.insert(
                0,
                SpeechLanguage { code: "auto".into(), name: t("lang.detect"), native: t("lang.detect"), common: true },
            );
        }
        Target::Speak => {
            if let Some(langs) = super::speak::model_languages(s) {
                list.retain(|l| langs.contains(&l.code));
            }
        }
        Target::Design => {
            if let Some(langs) = super::design::languages(s) {
                list.retain(|l| langs.contains(&l.code));
            }
        }
        Target::Reference => {
            // The voice's own language already has `reference.wav`.
            let own = super::shell::active_voice(s).map(|v| v.lang().to_owned()).unwrap_or_default();
            list.retain(|l| l.code != own);
        }
        _ => {}
    }
    list
}

pub fn chip(p: &Palette, key: &str, label: &str, target: Target, enabled: bool) -> El {
    let k = key.to_owned();
    dropdown_chip(
        *p,
        key,
        &GLOBE,
        label,
        tf("lang.chip_label", &[("lang", &label)]),
        enabled,
        move |s: &mut AppState| open(s, target, &k),
    )
}

fn matches(l: &SpeechLanguage, q: &str) -> bool {
    q.is_empty()
        || l.code == q
        || l.name.to_lowercase().contains(q)
        || l.native.to_lowercase().contains(q)
        || own_name(l).to_lowercase().contains(q)
}

/// How clearly the language will be spoken, in the lists that choose what is spoken.
fn clarity(s: &AppState, p: &Palette, target: Target, code: &str) -> Option<El> {
    let spoken = matches!(target, Target::Speak | Target::RedubTo);
    super::speak::clarity(s, code).filter(|_| spoken).and_then(|status| super::speak::clarity_badge(*p, code, status))
}

fn row_el(s: &AppState, p: &Palette, target: Target, l: &SpeechLanguage, on: bool) -> El {
    let code = l.code.clone();
    let main = display(l);
    let own = capitalized(own_name(l));
    let sub = if main == own || l.code == "auto" { String::new() } else { own.clone() };
    row()
        .key(format!("lang-{}", l.code))
        .role("button")
        .label(own)
        .checked(on)
        .w_full()
        .h(32.0)
        .px(12.0)
        .gap(10.0)
        .center_y()
        .radius(16.0)
        .fill(if on { p.accent.alpha(0.16) } else { Color::TRANSPARENT })
        .hover(p.glass_hover)
        .focusable(true)
        .motion(motion::UI)
        .on_press(move |s: &mut AppState| pick(s, target, &code))
        .child(text(main).font(ty::LABEL).color(p.text).truncate().a11y_hidden())
        .child(text(sub).font(ty::CAPTION).color(p.text_faint).grow(1.0).min_w(0.0).truncate().a11y_hidden())
        .children(on.then(|| icon_el(&icons::CHECK, 14.0, p.accent)))
        .children(clarity(s, p, target, &l.code))
        .children(if target == Target::Design { super::design::language_tags(s, *p, &l.code) } else { Vec::new() })
}

pub fn overlay(s: &AppState, p: &Palette) -> Option<El> {
    let (target, anchor) = s.langpick.open.clone()?;
    let scrim = el().key("lang-scrim").pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0)).on_press(close);
    let q = s.langpick.search.text.trim().to_lowercase();
    let cur = current(s, target);
    let opts = options(s, target);
    // Room for a focused row's ring, which the scrolling list would clip.
    let mut list = col().w_full().gap(1.0).padding(3.0);
    if q.is_empty() {
        list = list.child(text(t("lang.common")).font(ty::OVERLINE).color(p.text_faint).px(12.0).pt(4.0).pb(2.0));
        for l in opts.iter().filter(|l| l.common) {
            list = list.child(row_el(s, p, target, l, l.code == cur));
        }
        list = list.child(text(t("lang.all")).font(ty::OVERLINE).color(p.text_faint).px(12.0).pt(10.0).pb(2.0));
        for l in opts.iter().filter(|l| !l.common) {
            list = list.child(row_el(s, p, target, l, l.code == cur));
        }
    } else {
        let found: Vec<&SpeechLanguage> = opts.iter().filter(|l| matches(l, &q)).collect();
        if found.is_empty() {
            list = list.child(text(t("lang.no_match")).font(ty::CAPTION).color(p.text_faint).px(12.0).py(8.0));
        }
        for l in found {
            list = list.child(row_el(s, p, target, l, l.code == cur));
        }
    }
    let title = match target {
        Target::Speak => t("lang.title_speak"),
        Target::RedubFrom => t("lang.title_redub_from"),
        Target::RedubTo => t("lang.title_redub_to"),
        Target::Reference => t("lang.title_reference"),
        Target::MediaRef => t("lang.title_media_reference"),
        Target::Import | Target::Design => t("lang.title_voice"),
        Target::Record => t("lang.title_record"),
        Target::RecordText => t("lang.title_record_text"),
    };
    let search = kit::submit_field(
        p,
        &s.langpick.search,
        &t("lang.search"),
        |s: &mut AppState| &mut s.langpick.search,
        move |s: &mut AppState| {
            let q = s.langpick.search.text.trim().to_lowercase();
            if let Some(l) = options(s, target).into_iter().find(|l| matches(l, &q)) {
                pick(s, target, &l.code);
            }
        },
    );
    let align = if matches!(target, Target::Record | Target::RecordText) { Align::Start } else { Align::End };
    let panel = col()
        .key("lang-menu")
        .w(if target == Target::Design { 400.0 } else { 330.0 })
        .padding(10.0)
        .gap(8.0)
        .radius(radius::PANEL + 4.0)
        .fill(rune::oklcha(0.2, 0.03, 255.0, 0.97))
        .gradient(p.glass_top, p.glass_bottom)
        .border_gradient(1.0, p.rim_top, p.rim_bottom)
        .shadow(18.0, 50.0, p.shadow)
        .backdrop_blur(28.0)
        .min_h(0.0)
        .anchored_fit(anchor, Side::Bottom, align, 8.0)
        .transition(rune::Transition::scale(0.98))
        .child(text(title).font(ty::TITLE).color(p.text).px(4.0))
        .child(row().w_full().child(search))
        .child(
            col()
                .key("lang-list")
                .w_full()
                .h(330.0)
                .shrink()
                .min_h(0.0)
                .scroll(ScrollSpec { stick_bottom: false })
                .scroll_edge_fade(12.0)
                .child(list),
        );
    Some(
        el().key("lang-menu-layer")
            .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
            .child(scrim)
            .child(glass_edge(*p, panel)),
    )
}

pub static GLOBE: rune::Icon = rune::Icon {
    name: "globe",
    view: 16.0,
    body: concat!(
        r#"<g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">"#,
        r#"<circle cx="8" cy="8" r="6"/><path d="M2 8H14"/><path d="M8 2C9.8 4 9.8 12 8 14C6.2 12 6.2 4 8 2Z"/>"#,
        "</g>"
    ),
};

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ui::record::RecLang;

    fn rec(codes: &[&str]) -> Vec<RecLang> {
        codes.iter().map(|c| RecLang { code: (*c).into(), name: name(c), native: String::new() }).collect()
    }

    fn spoken(codes: &[&str]) -> Vec<SpeechLanguage> {
        codes
            .iter()
            .map(|c| SpeechLanguage { code: (*c).into(), name: name(c), native: String::new(), common: *c == "en" })
            .collect()
    }

    fn codes(list: &[SpeechLanguage]) -> Vec<&str> {
        list.iter().map(|l| l.code.as_str()).collect()
    }

    #[test]
    fn record_offers_the_languages_with_texts_that_a_model_speaks() {
        let mut s = AppState::default();
        s.record.languages = rec(&["en", "he", "ja", "km"]);
        s.shell.languages = spoken(&["en", "ja", "uk"]);
        let list = record_options(&s);
        assert_eq!(codes(&list), ["en", "ja"]);
        assert!(list[0].common && !list[1].common);
        s.shell.languages = spoken(&["uk"]);
        assert_eq!(codes(&record_options(&s)), ["en", "he", "ja", "km"]);
    }

    #[test]
    fn the_text_language_can_be_detected() {
        let mut s = AppState::default();
        s.record.languages = rec(&["en", "ja"]);
        s.shell.languages = spoken(&["en", "ja"]);
        assert_eq!(codes(&options(&s, Target::RecordText)), ["auto", "en", "ja"]);
        pick(&mut s, Target::RecordText, "ja");
        assert_eq!(s.record.own_language.as_deref(), Some("ja"));
        assert_eq!(current(&s, Target::RecordText), "ja");
        pick(&mut s, Target::RecordText, "auto");
        assert_eq!((s.record.own_language.as_deref(), current(&s, Target::RecordText).as_str()), (None, "auto"));
    }
}
