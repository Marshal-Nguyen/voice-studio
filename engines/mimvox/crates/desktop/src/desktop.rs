use std::path::Path;

use crate::engine::path::{self, FullPath, PathArgs};

pub fn app_id() -> &'static str {
    if std::env::var_os("APPIMAGE").is_some() { APPIMAGE_ID } else { "mimvox" }
}

const APPIMAGE_ID: &str = "mimvox-appimage";

/// What makes a file manager start the app for a licence file; `mimvox.desktop` names the same type.
const LICENCE_TYPE: &str = "application/x-mimvox-licence";
/// The .deb ships the same file (`scripts/build/deb/finish.sh`), so the type is known before the first start.
const LICENCE_XML: &str = include_str!("../mimvox-licence.xml");

pub fn integrate() {
    let Some(data) = dirs::data_dir().and_then(|data| FullPath::full(data).ok()) else { return };
    if mimvox_licence::available() {
        match add_licence_type(&data) {
            Ok(true) => refresh("update-mime-database", &data.join("mime")),
            Ok(false) => {}
            Err(e) => eprintln!("mimvox: licence files will not open the app: {e}"),
        }
    }
    let Some(image) = std::env::var_os("APPIMAGE").and_then(|image| FullPath::full(image).ok()) else { return };
    if let Err(e) = add_entry(&image, &data) {
        eprintln!("mimvox: the AppImage was not added to the list of apps: {e}");
        return;
    }
    show_icon(&image, &data);
}

/// Returns whether the type is new here.
fn add_licence_type(data: &FullPath) -> std::io::Result<bool> {
    let file = data.join("mime/packages/mimvox-licence.xml");
    let fresh = !file.read().is_ok_and(|old| old == LICENCE_XML.as_bytes());
    write_if_changed(&file, LICENCE_XML.as_bytes())?;
    Ok(fresh)
}

/// Not there on every system; the desktop then finds the change later or not at all.
fn refresh(tool: &'static str, folder: &FullPath) {
    let mut run = path::program(tool);
    if let Ok(run) = run.path_arg(folder) {
        let _ = run.status();
    }
}

fn icon_path(data: &FullPath) -> FullPath {
    data.join("icons/hicolor/512x512/apps/mimvox-appimage.png")
}

fn link_path(data: &FullPath) -> FullPath {
    data.join("mimvox-appimage/mimvox")
}

/// An update renamed the AppImage: the menu entry starts it under its new name at once, not after the next start.
pub fn follow(image: &FullPath) {
    let Some(data) = dirs::data_dir().and_then(|data| FullPath::full(data).ok()) else { return };
    if let Err(e) = follow_in(image, &data) {
        eprintln!("mimvox: the menu entry still points at the old AppImage: {e}");
    }
}

fn follow_in(image: &FullPath, data: &FullPath) -> std::io::Result<()> {
    let link = link_path(data);
    if link.symlink_metadata().is_err() {
        return Ok(());
    }
    relink(image, &link)
}

fn add_entry(image: &FullPath, data: &FullPath) -> std::io::Result<()> {
    write_if_changed(&icon_path(data), crate::ICON_PNG)?;
    let link = link_path(data);
    relink(image, &link)?;
    let entry = data.join("applications/mimvox-appimage.desktop");
    let known = entry.read().is_ok_and(|old| old == desktop_entry(&link).as_bytes());
    write_if_changed(&entry, desktop_entry(&link).as_bytes())?;
    if !known {
        refresh("update-desktop-database", &data.join("applications"));
    }
    Ok(())
}

fn relink(image: &FullPath, link: &FullPath) -> std::io::Result<()> {
    if link.read_link().ok().as_deref() == Some(image.as_path()) {
        return Ok(());
    }
    if let Some(folder) = link.parent() {
        folder.create_dir_all()?;
    }
    let fresh = link.with_extension("new");
    let _ = fresh.remove_file();
    fresh.symlink_to(image)?;
    fresh.rename(link)
}

fn show_icon(image: &FullPath, data: &FullPath) {
    let mut uri = String::from("file://");
    for b in icon_path(data).as_os_str().as_encoded_bytes() {
        if b.is_ascii_alphanumeric() || b"/-._~".contains(b) {
            uri.push(*b as char);
        } else {
            uri.push_str(&format!("%{b:02X}"));
        }
    }
    let mut info = path::program("gio");
    let Ok(info) = info.args(["info", "-a", "metadata::custom-icon"]).path_arg(image) else { return };
    if info.output().is_ok_and(|shown| !String::from_utf8_lossy(&shown.stdout).contains(&uri)) {
        let mut set = path::program("gio");
        if let Ok(set) = set.args(["set", "-t", "string"]).path_arg(image) {
            let _ = set.args(["metadata::custom-icon", &uri]).status();
        }
    }
}

fn write_if_changed(path: &FullPath, bytes: &[u8]) -> std::io::Result<()> {
    if path.read().is_ok_and(|old| old == bytes) {
        return Ok(());
    }
    if let Some(folder) = path.parent() {
        folder.create_dir_all()?;
    }
    let fresh = path.with_extension("new");
    fresh.write(bytes)?;
    fresh.rename(path)
}

fn desktop_entry(image: &Path) -> String {
    let mut quoted = String::new();
    for c in image.to_string_lossy().chars() {
        if matches!(c, '"' | '`' | '$' | '\\') {
            quoted.push('\\');
        }
        if c == '%' {
            quoted.push('%');
        }
        quoted.push(c);
    }
    let comments: String = include_str!("../mimvox.desktop")
        .lines()
        .filter(|line| line.starts_with("Comment["))
        .map(|line| format!("{line}\n"))
        .collect();
    format!(
        "[Desktop Entry]\nType=Application\nName=Mimvox\nComment=Clone your own voice and speak any text with it\n\
         {comments}Exec=\"{quoted}\" %U\nIcon={APPIMAGE_ID}\nTerminal=false\nCategories=Audio;AudioVideo;\n\
         MimeType={LICENCE_TYPE};\nStartupWMClass={APPIMAGE_ID}\n"
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn full(path: std::path::PathBuf) -> FullPath {
        FullPath::full(path).unwrap()
    }

    #[test]
    fn an_appimage_adds_its_icon_and_its_entry() {
        let folder = std::env::temp_dir().join(format!("mimvox-desktop-{}", std::process::id()));
        let image = full(folder.join("my apps").join("Mimvox_0.6.0_x86_64.AppImage"));
        std::fs::create_dir_all(image.parent().unwrap()).unwrap();
        std::fs::write(&image, b"").unwrap();
        let data = full(folder.join("share"));
        add_entry(&image, &data).unwrap();
        let entry = std::fs::read_to_string(data.join("applications/mimvox-appimage.desktop")).unwrap();
        let link = data.join("mimvox-appimage/mimvox");
        assert!(entry.contains(&format!("Exec=\"{}\" %U\n", link.display())));
        assert!(entry.contains("\nMimeType=application/x-mimvox-licence;\n"));
        assert!(add_licence_type(&data).unwrap() && !add_licence_type(&data).unwrap());
        let known = std::fs::read_to_string(data.join("mime/packages/mimvox-licence.xml")).unwrap();
        assert!(known.contains("<glob pattern=\"*.mvxlic\"/>") && known.contains(LICENCE_TYPE));
        assert!(include_str!("../mimvox.desktop").contains(&format!("MimeType={LICENCE_TYPE};\n")));
        assert!(entry.contains("StartupWMClass=mimvox-appimage"));
        assert!(entry.contains("\nComment[uk]=Клонуйте власний голос"));
        assert_eq!(entry.matches("\nComment[").count(), crate::i18n::Lang::ALL.len() - 1);
        assert_eq!(std::fs::read_link(&link).unwrap(), image.as_path());
        assert_eq!(
            std::fs::read(data.join("icons/hicolor/512x512/apps/mimvox-appimage.png")).unwrap(),
            crate::ICON_PNG
        );
        let moved = image.with_file_name("Mimvox_0.6.1_x86_64.AppImage").unwrap();
        std::fs::rename(&image, &moved).unwrap();
        add_entry(&moved, &data).unwrap();
        assert_eq!(std::fs::read_link(&link).unwrap(), moved.as_path());
        assert_eq!(std::fs::read_to_string(data.join("applications/mimvox-appimage.desktop")).unwrap(), entry);
        std::fs::remove_dir_all(&folder).unwrap();
    }

    #[test]
    fn a_renamed_appimage_moves_the_entry_link_only_when_there_is_one() {
        let folder = std::env::temp_dir().join(format!("mimvox-follow-{}", std::process::id()));
        let data = full(folder.join("share"));
        let old = full(folder.join("Mimvox_0.10.1_x86_64.AppImage"));
        let new = full(folder.join("Mimvox_0.10.2_x86_64.AppImage"));
        follow_in(&new, &data).unwrap();
        assert!(std::fs::symlink_metadata(link_path(&data)).is_err());
        std::fs::create_dir_all(&folder).unwrap();
        std::fs::write(&old, b"").unwrap();
        add_entry(&old, &data).unwrap();
        std::fs::rename(&old, &new).unwrap();
        follow_in(&new, &data).unwrap();
        assert_eq!(std::fs::read_link(link_path(&data)).unwrap(), new.as_path());
        std::fs::remove_dir_all(&folder).unwrap();
    }

    #[test]
    fn an_exec_path_is_quoted() {
        let entry = desktop_entry(Path::new("/home/a\"b/$x/50%x/Mimvox.AppImage"));
        assert!(entry.contains("Exec=\"/home/a\\\"b/\\$x/50%%x/Mimvox.AppImage\" %U\n"));
    }

    #[test]
    fn every_language_has_its_menu_line_and_microphone_prompt() {
        use crate::i18n::Lang;
        let dir = Path::new(env!("CARGO_MANIFEST_DIR"));
        let entry = include_str!("../mimvox.desktop");
        let plist = std::fs::read_to_string(dir.join("Info.plist")).unwrap();
        for lang in Lang::ALL {
            let code = lang.code();
            let prompt = std::fs::read_to_string(dir.join(format!("macos/{code}.lproj/InfoPlist.strings"))).unwrap();
            assert!(prompt.starts_with("\"NSMicrophoneUsageDescription\" = \""), "{code}");
            assert!(plist.contains(&format!("<string>{code}</string>")), "{code}");
            if lang != Lang::En {
                let locale = if lang == Lang::ZhHans { "zh_CN".to_owned() } else { code.replace('-', "_") };
                assert!(entry.contains(&format!("\nComment[{locale}]=")), "{code}");
            }
        }
    }
}
