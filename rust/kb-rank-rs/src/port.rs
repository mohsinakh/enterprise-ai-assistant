//! The Rust port of `rust/kb_rank.py`: rank KB articles for a query.
//!
//! `rust-anything diff` checks behavior against what the source recorded.

#![forbid(unsafe_code)]

use std::cmp::Reverse;
use std::collections::HashSet;

/// Python's `str.split()` without arguments: it also splits at four ASCII separators.
fn py_split(text: &str) -> impl Iterator<Item = &str> {
    text.split(|c: char| c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c))
        .filter(|word| !word.is_empty())
}

/// Port of `rank_articles` (`rust/kb_rank.py`).
pub fn rank_articles(
    titles: Vec<String>,
    tags: Vec<Vec<String>>,
    contents: Vec<String>,
    words: Vec<String>,
) -> Result<Vec<i64>, String> {
    let words: HashSet<&str> = words.iter().map(String::as_str).collect();
    let score = |title: &str, tags: &[String], content: &str| {
        let title: HashSet<&str> = py_split(title).collect();
        let tag_hits = tags.iter().filter(|t| words.iter().any(|w| t.contains(w)));
        let content_hits = words.iter().filter(|w| content.contains(**w));
        words.intersection(&title).count() * 3 + tag_hits.count() * 2 + content_hits.count()
    };
    let mut scored: Vec<(i64, usize)> = (0..)
        .zip(titles.iter().zip(&tags).zip(&contents))
        .map(|(i, ((title, tags), content))| (i, score(title, tags, content)))
        .filter(|&(_, score)| score > 0)
        .collect();
    scored.sort_by_key(|&(_, score)| Reverse(score)); // stable, as Python's sort is
    Ok(scored.into_iter().map(|(i, _)| i).collect())
}
