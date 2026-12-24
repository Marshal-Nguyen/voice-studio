use super::components::{Button, icon_button, icon_el, icons, segmented, switch};
use super::theme::{Palette, motion, radius, ty};
use crate::engine::path::FullPath;
use crate::engine::protocol::VideoImage;
use crate::i18n::{t, tf};
use crate::state::AppState;
use rune::{Cursor, Drag, El, Phase, ScrollSpec, TextEdit, col, edit_access, el, row, text, text_input};
use std::path::{Path, PathBuf};

const IMAGE_EXTS: [&str; 5] = ["jpg", "jpeg", "png", "webp", "bmp"];

pub struct Photo {
    pub id: u64,
    pub path: PathBuf,
    pub start: TextEdit,
    thumb: Option<rune::Image>,
    thumb_asked: bool,
    thumb_failed: bool,
}

impl Photo {
    fn new(id: u64, path: PathBuf, start: TextEdit) -> Photo {
        Photo { id, path, start, thumb: None, thumb_asked: false, thumb_failed: false }
    }
}

pub struct Photos {
    pub on: bool,
    pub list: Vec<Photo>,
    /// Fade in from black, and from each photo into the next.
    pub fade: bool,
    /// Without photos, a video's picture is black instead of its own.
    pub black: bool,
    next: u64,
    picking: bool,
    /// The photo being dragged and how far the pointer has gone.
    dragging: Option<(u64, f32)>,
    /// Edited by a start field whose photo was just removed.
    spare: TextEdit,
}

impl Default for Photos {
    fn default() -> Self {
        Photos {
            on: false,
            list: Vec::new(),
            fade: false,
            black: false,
            next: 0,
            picking: false,
            dragging: None,
            spare: TextEdit::new(""),
        }
    }
}

/// Where a photo list lives: the prefix of its keys, the list, and the length of the sound it goes under.
#[derive(Clone, Copy)]
pub struct Owner {
    pub key: &'static str,
    pub photos: fn(&mut AppState) -> &mut Photos,
    pub duration: fn(&AppState) -> f32,
}

pub fn even_starts(n: usize, duration: f32) -> Vec<f64> {
    (0..n).map(|i| f64::from(duration) * i as f64 / n as f64).collect()
}

/// Seconds (`12`, `7.5`) or m:ss (`1:05`).
pub fn parse_start(t: &str) -> Option<f64> {
    let t = t.trim().replace(',', ".");
    let (min, sec) = match t.split_once(':') {
        Some((m, sec)) => (m.trim().parse::<u32>().ok()?, sec.trim()),
        None => (0, t.as_str()),
    };
    if sec.is_empty() || !sec.chars().all(|c| c.is_ascii_digit() || c == '.') {
        return None;
    }
    let secs: f64 = sec.parse().ok()?;
    if t.contains(':') && secs >= 60.0 {
        return None;
    }
    Some(f64::from(min) * 60.0 + secs)
}

pub fn fmt_start(t: f64) -> String {
    let whole = t.max(0.0).round() as u64;
    format!("{}:{:02}", whole / 60, whole % 60)
}

fn file_name(p: &Path) -> String {
    p.file_name().map_or_else(|| p.display().to_string(), |n| n.to_string_lossy().into_owned())
}

impl Photos {
    pub fn clear(&mut self) {
        self.list.clear();
        self.on = false;
    }

    /// The start fields still show the even spacing (to the second), or are empty while the length is unknown.
    fn evenly_timed(&self, duration: f32) -> bool {
        let even = even_starts(self.list.len(), duration);
        self.list.iter().zip(even).skip(1).all(|(p, at)| {
            if duration > 0.0 {
                parse_start(&p.start.text).is_some_and(|t| (t - at).abs() <= 0.5 + 1e-6)
            } else {
                p.start.text.trim().is_empty()
            }
        })
    }

    fn respread(&mut self, duration: f32) {
        let even = even_starts(self.list.len(), duration);
        for (p, at) in self.list.iter_mut().zip(even) {
            p.start = TextEdit::new(if duration > 0.0 { fmt_start(at) } else { String::new() });
        }
    }

    pub fn fades(&self) -> bool {
        self.on && self.fade && !self.list.is_empty()
    }

    /// Back to even spacing, after starts were typed.
    pub fn spread(&mut self, duration: f32) {
        self.respread(duration);
    }

    /// One place up (`step` -1) or down; the start times stay where they are, so the photos swap their times.
    pub fn shift(&mut self, id: u64, step: i32) -> bool {
        let Some(i) = self.list.iter().position(|p| p.id == id) else { return false };
        let j = i as i64 + i64::from(step);
        if j < 0 || j as usize >= self.list.len() {
            return false;
        }
        let j = j as usize;
        self.list.swap(i, j);
        let (a, b) = (i.min(j), i.max(j));
        let (head, tail) = self.list.split_at_mut(b);
        std::mem::swap(&mut head[a].start, &mut tail[0].start);
        true
    }

    pub fn replace(&mut self, id: u64, path: PathBuf) {
        if let Some(p) = self.list.iter_mut().find(|p| p.id == id) {
            p.path = path;
            (p.thumb, p.thumb_asked, p.thumb_failed) = (None, false, false);
        }
    }

    /// Photos as they were saved: each path with its start as typed.
    pub fn restore(&mut self, on: bool, saved: Vec<(PathBuf, String)>) {
        self.clear();
        self.on = on;
        for (path, start) in saved {
            self.next += 1;
            self.list.push(Photo::new(self.next, path, TextEdit::new(&start)));
        }
    }

    pub fn add(&mut self, paths: Vec<PathBuf>, duration: f32) {
        let even = self.evenly_timed(duration);
        let from = self.list.len();
        let last = match self.list.last() {
            Some(p) if from > 1 => parse_start(&p.start.text).unwrap_or(0.0),
            _ => 0.0,
        };
        for path in paths {
            self.next += 1;
            self.list.push(Photo::new(self.next, path, TextEdit::new("")));
        }
        if even {
            self.respread(duration);
        } else if duration > 0.0 {
            let added = self.list.len() - from;
            let span = (f64::from(duration) - last).max(0.0);
            for (j, p) in self.list[from..].iter_mut().enumerate() {
                p.start = TextEdit::new(fmt_start(last + span * (j + 1) as f64 / (added + 1) as f64));
            }
        }
    }

    pub fn remove(&mut self, id: u64, duration: f32) {
        let even = self.evenly_timed(duration);
        self.list.retain(|p| p.id != id);
        if even {
            self.respread(duration);
        }
    }

    /// Evenly spaced photos are sent without starts: the engine spreads them exactly.
    pub fn images(&self, duration: f32) -> Result<Vec<VideoImage>, String> {
        if self.evenly_timed(duration) {
            return Ok(self.list.iter().map(|p| VideoImage { path: p.path.clone(), start: None }).collect());
        }
        let mut out: Vec<VideoImage> = Vec::with_capacity(self.list.len());
        for (i, p) in self.list.iter().enumerate() {
            let name = file_name(&p.path);
            let start = if i == 0 {
                0.0
            } else {
                let at = parse_start(&p.start.text).ok_or_else(|| tf("photos.bad_start", &[("photo", &name)]))?;
                if out.last().and_then(|v| v.start).is_some_and(|prev| at <= prev) {
                    return Err(tf("photos.not_after_previous", &[("photo", &name)]));
                }
                if duration > 0.0 && at >= f64::from(duration) {
                    return Err(tf("photos.after_end", &[("photo", &name), ("end", &fmt_start(duration.into()))]));
                }
                at
            };
            out.push(VideoImage { path: p.path.clone(), start: Some(start) });
        }
        Ok(out)
    }

    /// What goes with the request: nothing while Black is chosen.
    pub fn chosen(&self, duration: f32) -> Result<Vec<VideoImage>, String> {
        if self.on { self.images(duration) } else { Ok(Vec::new()) }
    }

    fn start_mut(&mut self, id: u64) -> &mut TextEdit {
        match self.list.iter_mut().find(|p| p.id == id) {
            Some(p) => &mut p.start,
            None => &mut self.spare,
        }
    }
}

/// Makes the previews of photos that have none yet, in the background.
pub fn settle(s: &mut AppState, o: Owner) {
    if s.shell.scripted() || super::shell::headless_run() {
        return;
    }
    let todo: Vec<(u64, PathBuf)> = (o.photos)(s)
        .list
        .iter_mut()
        .filter(|p| !p.thumb_asked)
        .map(|p| {
            p.thumb_asked = true;
            (p.id, p.path.clone())
        })
        .collect();
    if todo.is_empty() {
        return;
    }
    std::thread::spawn(move || {
        for (id, path) in todo {
            let thumb = FullPath::full(&path).ok().and_then(|p| super::ffmpeg::thumbnail(&p));
            crate::ui::events::post(move |s| {
                let image = thumb.and_then(|t| super::shell::image_cache(s).map(|c| c.file(&t, 48.0, 2.0)));
                if let Some(p) = (o.photos)(s).list.iter_mut().find(|p| p.id == id && p.path == path) {
                    p.thumb_failed = image.is_none();
                    p.thumb = image;
                }
            });
        }
    });
}

fn pick_picture(s: &mut AppState, o: Owner, photos: bool, black: bool) {
    let f = (o.photos)(s);
    f.on = photos;
    f.black = black;
    if photos && f.list.is_empty() {
        pick(s, o);
    }
}

fn pick(s: &mut AppState, o: Owner) {
    if (o.photos)(s).picking || s.shell.scripted() {
        return;
    }
    (o.photos)(s).picking = true;
    std::thread::spawn(move || {
        let files = rfd::FileDialog::new()
            .set_title(crate::i18n::t("dialog.add_photos"))
            .add_filter(crate::i18n::t("dialog.filter_images"), &IMAGE_EXTS[..])
            .pick_files()
            .unwrap_or_default();
        crate::ui::events::post(move |s| {
            super::handoff::bring_in(s, files, move |s, files| on_picked(s, o, files));
        });
    });
}

fn pick_replacement(s: &mut AppState, o: Owner, id: u64) {
    if (o.photos)(s).picking || s.shell.scripted() {
        return;
    }
    (o.photos)(s).picking = true;
    std::thread::spawn(move || {
        let file = rfd::FileDialog::new()
            .set_title(crate::i18n::t("dialog.replace_photo"))
            .add_filter(crate::i18n::t("dialog.filter_images"), &IMAGE_EXTS[..])
            .pick_file();
        crate::ui::events::post(move |s| {
            (o.photos)(s).picking = false;
            super::handoff::bring_in(s, file.into_iter().collect(), move |s, files| {
                if let Some(path) = files.into_iter().next() {
                    (o.photos)(s).replace(id, path.to_path_buf());
                }
            });
        });
    });
}

/// Where a dragged photo would land: its row follows the pointer, and it moves there when it is let go.
fn drop_index(f: &Photos) -> Option<(usize, usize, f32)> {
    let (id, dy) = f.dragging?;
    let i = f.list.iter().position(|p| p.id == id)?;
    let last = f.list.len().saturating_sub(1) as f32;
    let dy = dy.clamp(-(i as f32) * ROW_H, (last - i as f32) * ROW_H);
    let to = (i as f32 + (dy / ROW_H).round()).clamp(0.0, last) as usize;
    Some((i, to, dy))
}

fn drag_photo(s: &mut AppState, o: Owner, id: u64, d: &mut Drag) {
    let f = (o.photos)(s);
    match d.phase {
        Phase::Down => f.dragging = Some((id, 0.0)),
        Phase::Move => f.dragging = Some((id, d.dy)),
        _ => {
            if !d.cancelled()
                && let Some((i, to, _)) = drop_index(f)
            {
                let step = if to > i { 1 } else { -1 };
                for _ in 0..i.abs_diff(to) {
                    f.shift(id, step);
                }
            }
            f.dragging = None;
        }
    }
}

const ROW_H: f32 = 38.0;

fn on_picked(s: &mut AppState, o: Owner, files: Vec<FullPath>) {
    let duration = (o.duration)(s);
    let f = (o.photos)(s);
    f.picking = false;
    if files.is_empty() {
        if f.list.is_empty() {
            f.on = false;
        }
        return;
    }
    f.add(files.iter().map(|f| f.to_path_buf()).collect(), duration);
    f.on = true;
}

/// `shift`: how far the row is drawn from its place, while a photo is dragged; `dragging`: it is that photo.
fn photo_row(p: Palette, o: Owner, i: usize, ph: &Photo, duration: f32, shift: f32, dragging: bool) -> El {
    let (id, name, key) = (ph.id, file_name(&ph.path), o.key);
    let at = if i == 0 {
        row()
            .key(format!("{key}-photo-at-{id}"))
            .w(64.0)
            .h(28.0)
            .px(10.0)
            .center_y()
            .radius(radius::CONTROL)
            .fill(p.well)
            .border(1.0, p.well_rim)
            .opacity(0.6)
            .help(t("photos.first_help"))
            .child(text("0:00").font(ty::NUM).color(p.text))
    } else {
        let empty_ok = duration <= 0.0 && ph.start.text.trim().is_empty();
        let bad = !empty_ok && parse_start(&ph.start.text).is_none();
        let rim = if ph.start.focused {
            p.accent.alpha(0.8)
        } else if bad {
            p.bad.alpha(0.7)
        } else {
            p.well_rim
        };
        let hint = if duration > 0.0 { t("photos.hint_time") } else { t("photos.hint_auto") };
        row()
            .key(format!("{key}-photo-at-{id}"))
            .w(64.0)
            .h(28.0)
            .px(10.0)
            .center_y()
            .radius(radius::CONTROL)
            .fill(p.well)
            .border(1.0, rim)
            .help(t("photos.start_help"))
            .child(
                text_input(&ph.start, ty::NUM)
                    .key(format!("{key}-photo-in-{id}"))
                    .label(tf("photos.start_label", &[("photo", &name)]))
                    .single_line()
                    .w_full()
                    .color(p.text)
                    .placeholder(hint, p.text_faint)
                    .caret(p.accent, p.accent.alpha(0.35))
                    .on_edit(edit_access(move |s: &mut AppState| (o.photos)(s).start_mut(id))),
            )
    };
    let grip = el()
        .key(format!("{key}-photo-grip-{id}"))
        .size(22.0, 30.0)
        .center()
        .cursor(if dragging { Cursor::Grabbing } else { Cursor::Grab })
        .help(t("photos.drag_help"))
        .child(icon_el(&icons::GRIP, 16.0, if dragging { p.accent } else { p.text_dim }))
        .on_drag(move |s: &mut AppState, d: &mut Drag, tx| {
            if matches!(d.phase, Phase::Move) {
                tx.animated();
            }
            drag_photo(s, o, id, d);
        });
    let replace =
        icon_button(p, &format!("{key}-photo-replace-{id}"), &icons::FOLDER, &t("photos.replace"), move |s| {
            pick_replacement(s, o, id)
        });
    let mut line = row()
        .key(format!("{key}-photo-{id}"))
        .w_full()
        .h(ROW_H)
        .gap(6.0)
        .px(4.0)
        .center_y()
        .radius(radius::CONTROL)
        .offset(0.0, shift);
    line = if dragging {
        line.motion(rune::Spring::NONE).raise().fill(p.glass_hover).shadow(3.0, 10.0, p.shadow_soft)
    } else {
        line.motion(motion::UI)
    };
    let preview =
        el().key(format!("{key}-photo-thumb-{id}")).size(48.0, 27.0).radius(4.0).fill(p.well).border(1.0, p.well_rim);
    let preview = match ph.thumb.as_ref().filter(|t| t.is_ready() && t.error().is_none()) {
        Some(t) => Some(preview.pixels_fit(t.pixels(), rune::SurfaceFit::Fill)),
        // An empty box while the preview is made; none where it cannot be (no ffmpeg, a screenshot run).
        None => (ph.thumb_asked && !ph.thumb_failed).then_some(preview),
    };
    line.child(grip)
        .children(preview)
        .child(text(name).font(ty::LABEL).color(p.text).truncate().grow(1.0).min_w(0.0))
        .child(replace)
        .child(at)
        .child(icon_button(p, &format!("{key}-photo-rm-{id}"), &icons::CLOSE, &t("photos.remove"), move |s| {
            let duration = (o.duration)(s);
            (o.photos)(s).remove(id, duration);
        }))
}

/// "Pictures: Black / Photos" ("Video / Black / Photos" over a `video`) and, with Photos, the box of photos.
pub fn block(p: Palette, o: Owner, f: &Photos, duration: f32, video: bool) -> Vec<El> {
    let pick_one = if video {
        let at = if f.on { 2 } else { usize::from(f.black) };
        let options: [&str; 3] = [&t("photos.video"), &t("photos.black"), &t("photos.photos")];
        segmented(p, &format!("{}-picture", o.key), &options, at, move |s, i| pick_picture(s, o, i == 2, i == 1))
    } else {
        let options: [&str; 2] = [&t("photos.black"), &t("photos.photos")];
        segmented(p, &format!("{}-picture", o.key), &options, usize::from(f.on), move |s, i| {
            pick_picture(s, o, i == 1, false)
        })
    };
    let mut out = vec![
        row()
            .w_full()
            .center_y()
            .justify_between()
            .child(text(t("photos.pictures")).font(ty::LABEL).color(p.text))
            .child(pick_one),
    ];
    if !f.on {
        return out;
    }
    let mut section = col()
        .key(format!("{}-photos-box", o.key))
        .w_full()
        .gap(8.0)
        .px(8.0)
        .py(8.0)
        .radius(radius::CONTROL + 4.0)
        .continuous_corners()
        .fill(p.glass)
        .border(1.0, p.rim_top.alpha(p.rim_top.a * 0.5));
    if !f.list.is_empty() {
        let mut list = col().w_full();
        let drop = drop_index(f);
        for (k, ph) in f.list.iter().enumerate() {
            let (shift, dragging) = match drop {
                Some((i, _, dy)) if k == i => (dy, true),
                Some((i, to, _)) if i < k && k <= to => (-ROW_H, false),
                Some((i, to, _)) if to <= k && k < i => (ROW_H, false),
                _ => (0.0, false),
            };
            list = list.child(photo_row(p, o, k, ph, duration, shift, dragging));
        }
        section = section.child(
            col()
                .key(format!("{}-photos", o.key))
                .w_full()
                .shrink()
                .min_h(0.0)
                .max_h(ROW_H * 5.0)
                .scroll(ScrollSpec { stick_bottom: false })
                .scroll_edge_fade(10.0)
                .child(list),
        );
    }
    let note = if f.list.is_empty() { t("photos.note_even") } else { t("photos.note_starts") };
    let add = Button::new(t("photos.add"))
        .small()
        .icon(&icons::PLUS)
        .key(format!("{}-photos-add", o.key))
        .disabled(f.picking)
        .on_press(move |s: &mut AppState| pick(s, o))
        .build(p);
    let mut controls = row().w_full().gap(10.0).center_y().child(add);
    if f.list.len() > 1 && !f.evenly_timed(duration) && duration > 0.0 {
        controls = controls.child(
            Button::new(t("photos.even_starts"))
                .small()
                .icon(&icons::REFRESH)
                .key(format!("{}-photos-even", o.key))
                .on_press(move |s: &mut AppState| {
                    let duration = (o.duration)(s);
                    (o.photos)(s).spread(duration);
                })
                .build(p),
        );
    }
    let fade = switch(p, &format!("{}-photos-fade", o.key), &t("photos.fade_help"), f.fade, true, move |s| {
        let f = (o.photos)(s);
        f.fade = !f.fade;
    });
    controls = controls.child(el().grow(1.0)).child(text(t("photos.fade")).font(ty::LABEL).color(p.text)).child(fade);
    section = section.child(controls).child(text(note).font(ty::CAPTION).color(p.text_faint).wrap());
    out.push(section);
    out.extend(f.images(duration).err().map(|e| text(e).font(ty::CAPTION).color(p.bad).wrap()));
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn with_photos(n: usize, duration: f32) -> Photos {
        let mut f = Photos { on: true, ..Default::default() };
        f.add((1..=n).map(|i| PathBuf::from(format!("/p/{i}.jpg"))).collect(), duration);
        f
    }

    fn starts(f: &Photos) -> Vec<String> {
        f.list.iter().map(|p| p.start.text.clone()).collect()
    }

    #[test]
    fn photos_are_spread_evenly() {
        let even = even_starts(10, 60.0);
        assert_eq!(even, (0..10).map(|i| f64::from(i) * 6.0).collect::<Vec<_>>());
        let mut f = with_photos(3, 60.0);
        assert_eq!(starts(&f), ["0:00", "0:20", "0:40"]);
        f.add(vec!["/p/4.jpg".into()], 60.0);
        assert_eq!(starts(&f), ["0:00", "0:15", "0:30", "0:45"]);
        let second = f.list[1].id;
        f.remove(second, 60.0);
        assert_eq!(starts(&f), ["0:00", "0:20", "0:40"]);
        let images = f.images(60.0).unwrap();
        assert!(images.iter().all(|i| i.start.is_none()));
        assert_eq!(starts(&with_photos(2, 0.0)), ["", ""]);
        f.on = false;
        assert_eq!(f.chosen(60.0), Ok(Vec::new()));
    }

    #[test]
    fn edited_starts_are_kept() {
        let mut f = with_photos(3, 60.0);
        f.list[1].start = TextEdit::new("15");
        f.add(vec!["/p/4.jpg".into()], 60.0);
        assert_eq!(starts(&f), ["0:00", "15", "0:40", "0:50"]);
        let at: Vec<_> = f.images(60.0).unwrap().iter().map(|i| i.start).collect();
        assert_eq!(at, [Some(0.0), Some(15.0), Some(40.0), Some(50.0)]);
        f.list[2].start = TextEdit::new("0:10");
        assert!(f.images(60.0).unwrap_err().contains("after the photo above"));
        f.list[2].start = TextEdit::new("1:30");
        assert!(f.images(60.0).unwrap_err().contains("after the end (1:00)"));
        f.list[2].start = TextEdit::new("soon");
        assert!(f.images(60.0).unwrap_err().starts_with("3.jpg: "));
    }

    #[test]
    fn a_moved_photo_takes_the_start_of_its_new_place() {
        let mut f = with_photos(3, 60.0);
        f.list[2].start = TextEdit::new("50");
        let first = f.list[0].id;
        assert!(f.shift(first, 1) && f.shift(first, 1) && !f.shift(first, 1));
        let paths: Vec<_> = f.list.iter().map(|p| p.path.to_string_lossy().into_owned()).collect();
        assert_eq!(paths, ["/p/2.jpg", "/p/3.jpg", "/p/1.jpg"]);
        assert_eq!(starts(&f), ["0:00", "0:20", "50"]);
        f.spread(60.0);
        assert_eq!(starts(&f), ["0:00", "0:20", "0:40"]);
        let second = f.list[1].id;
        f.dragging = Some((second, ROW_H * 1.6));
        assert_eq!(drop_index(&f).map(|(i, to, _)| (i, to)), Some((1, 2)));
        f.dragging = Some((second, -ROW_H * 9.0));
        assert_eq!(drop_index(&f), Some((1, 0, -ROW_H)));
        f.dragging = None;
        f.replace(first, "/p/new.png".into());
        assert_eq!(f.list[2].path, PathBuf::from("/p/new.png"));
        assert!(!f.fades());
        f.fade = true;
        assert!(f.fades());
    }

    #[test]
    fn start_times_read_seconds_or_minutes() {
        for (t, want) in [("12", 12.0), (" 7.5 ", 7.5), ("2,5", 2.5), ("1:05", 65.0), ("0:07.5", 7.5), ("12:00", 720.0)]
        {
            assert_eq!(parse_start(t), Some(want), "{t}");
        }
        for t in ["", "a", "-3", "+3", "1e2", "inf", "1:60", "1:", ":30", "1:2:3", "1.2.3"] {
            assert_eq!(parse_start(t), None, "{t}");
        }
        assert_eq!(fmt_start(65.4), "1:05");
        assert_eq!(fmt_start(3599.6), "60:00");
    }
}
