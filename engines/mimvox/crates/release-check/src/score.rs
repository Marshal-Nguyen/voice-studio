pub fn words(text: &str) -> Vec<String> {
    text.to_lowercase()
        .chars()
        .filter(|c| !matches!(c, '\'' | '’' | 'ʼ' | '\u{301}'))
        .map(|c| if c.is_alphanumeric() { c } else { ' ' })
        .collect::<String>()
        .split_whitespace()
        .map(str::to_owned)
        .collect()
}

/// Word error rate of `heard` against `expected`: word edits divided by the expected word count.
pub fn wer(expected: &str, heard: &str) -> f64 {
    let (a, b) = (words(expected), words(heard));
    if a.is_empty() {
        return if b.is_empty() { 0.0 } else { 1.0 };
    }
    let mut row: Vec<usize> = (0..=b.len()).collect();
    for (i, wa) in a.iter().enumerate() {
        let mut diagonal = row[0];
        row[0] = i + 1;
        for (j, wb) in b.iter().enumerate() {
            let substitute = diagonal + usize::from(wa != wb);
            diagonal = row[j + 1];
            row[j + 1] = substitute.min(row[j] + 1).min(row[j + 1] + 1);
        }
    }
    row[b.len()] as f64 / a.len() as f64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn punctuation_case_and_stress_marks_do_not_count() {
        assert_eq!(wer("The old keeper, at sunset.", "the old Keeper at sunset"), 0.0);
        assert_eq!(wer("Старий доглядач маяка.", "Стари\u{301}й догляда\u{301}ч маяка"), 0.0);
    }

    #[test]
    fn counts_substitutions_insertions_and_deletions() {
        assert_eq!(wer("one two three four", "one too three four"), 0.25);
        assert_eq!(wer("one two three four", "one two three four five"), 0.25);
        assert_eq!(wer("one two three four", "one three four"), 0.25);
        assert_eq!(wer("one two", ""), 1.0);
    }
}
