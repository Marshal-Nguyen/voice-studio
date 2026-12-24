use std::path::{Path, PathBuf};

use anyhow::{Context, Result, bail};

pub const UNRELEASED: &str = "## Unreleased";

/// `CHANGELOG.md` first, then every `docs/changelog/CHANGELOG_<XX>.md`.
pub fn files(repo: &Path) -> Result<Vec<PathBuf>> {
    let mut translated: Vec<PathBuf> = std::fs::read_dir(repo.join("docs/changelog"))
        .context("docs/changelog")?
        .map(|e| e.map(|e| e.path()))
        .collect::<Result<_, _>>()?;
    translated.retain(|p| p.extension().is_some_and(|e| e == "md"));
    translated.sort();
    Ok([vec![repo.join("CHANGELOG.md")], translated].concat())
}

/// The lines under `## Unreleased`, up to the next `## ` heading; `None` when there is no such heading.
fn unreleased(text: &str) -> Option<Vec<&str>> {
    let mut lines = text.lines();
    lines.find(|l| l.trim_end() == UNRELEASED)?;
    Some(lines.take_while(|l| !l.starts_with("## ")).collect())
}

fn entries(lines: &[&str]) -> usize {
    lines.iter().filter(|l| l.starts_with("* ")).count()
}

/// Every translation has as many entries under Unreleased as the English changelog.
pub fn check(texts: &[(String, String)]) -> Result<()> {
    let Some(((english_name, english), translations)) = texts.split_first() else { bail!("no changelogs") };
    let wanted = unreleased(english).map_or(0, |l| entries(&l));
    let wrong: Vec<String> = translations
        .iter()
        .filter_map(|(name, text)| {
            let found = unreleased(text).map_or(0, |l| entries(&l));
            (found != wanted).then(|| format!("{name}: {found}"))
        })
        .collect();
    if !wrong.is_empty() {
        bail!(
            "{english_name} has {wanted} entries under Unreleased; translations with another count: {}",
            wrong.join(", ")
        );
    }
    Ok(())
}

/// `## Unreleased` becomes `## <version>`.
pub fn rename(text: &str, version: &str) -> Result<String> {
    let lines: Vec<&str> = text.lines().collect();
    let at = lines.iter().position(|l| l.trim_end() == UNRELEASED).context("no Unreleased section")?;
    if entries(&unreleased(text).unwrap_or_default()) == 0 {
        bail!("the Unreleased section is empty");
    }
    let heading = format!("## {version}");
    let mut out: Vec<&str> = lines;
    out[at] = &heading;
    let mut joined = out.join("\n");
    if text.ends_with('\n') {
        joined.push('\n');
    }
    Ok(joined)
}

/// The English Unreleased entries, for the pull request: one line each, as GitHub shows every line end as a break.
pub fn notes(english: &str) -> String {
    let mut lines: Vec<String> = Vec::new();
    for line in unreleased(english).unwrap_or_default() {
        let text = line.trim_start();
        match lines.last_mut() {
            Some(last) if text.len() < line.len() && !text.starts_with("* ") => {
                last.push(' ');
                last.push_str(text);
            }
            _ => lines.push(line.to_owned()),
        }
    }
    lines.join("\n").trim().to_owned()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pair(name: &str, text: &str) -> (String, String) {
        (name.to_owned(), text.to_owned())
    }

    #[test]
    fn the_unreleased_heading_takes_the_version() {
        let text = "# Changelog\n\n## Unreleased\n\n* **A:** b\n  c\n\n## 0.10.5\n\n* old\n";
        let renamed = rename(text, "0.10.6").unwrap();
        assert_eq!(renamed, "# Changelog\n\n## 0.10.6\n\n* **A:** b\n  c\n\n## 0.10.5\n\n* old\n");
    }

    #[test]
    fn a_release_needs_entries() {
        assert!(rename("# C\n\n## 0.10.5\n\n* old\n", "0.10.6").is_err());
        assert!(rename("# C\n\n## Unreleased\n\n## 0.10.5\n\n* old\n", "0.10.6").is_err());
    }

    #[test]
    fn the_notes_have_no_wrapped_lines() {
        let text = "## Unreleased\n\n* **A:** b\n  c\n  **d**\n  * e\n    f\n* g\n\n## 0.1.0\n\n* x\n";
        assert_eq!(notes(text), "* **A:** b c **d**\n  * e f\n* g");
    }

    #[test]
    fn a_translation_missing_an_entry_is_named() {
        let en = pair("CHANGELOG.md", "## Unreleased\n\n* a\n* b\n\n## 0.1.0\n\n* x\n");
        let uk = pair("CHANGELOG_UK.md", "## Unreleased\n\n* а\n* б\n\n## 0.1.0\n\n* х\n");
        let de = pair("CHANGELOG_DE.md", "## Unreleased\n\n* a\n\n## 0.1.0\n\n* x\n");
        let ja = pair("CHANGELOG_JA.md", "## 0.1.0\n\n* x\n");
        assert!(check(&[en.clone(), uk.clone()]).is_ok());
        let error = check(&[en, uk, de, ja]).unwrap_err().to_string();
        assert!(error.contains("CHANGELOG_DE.md: 1") && error.contains("CHANGELOG_JA.md: 0"), "{error}");
    }

    #[test]
    fn every_change_since_the_last_release_is_translated() {
        let repo = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let texts: Vec<(String, String)> = files(&repo)
            .unwrap()
            .into_iter()
            .map(|p| (p.file_name().unwrap().to_string_lossy().into_owned(), std::fs::read_to_string(&p).unwrap()))
            .collect();
        assert_eq!(texts.len(), 16);
        check(&texts).unwrap();
    }
}
