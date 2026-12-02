#![forbid(unsafe_code)]

use std::fs;
use std::io::{BufRead, BufReader};
use std::path::Path;

pub const MAX_RESULTS: usize = 50;
pub const MAX_LINE_WIDTH: usize = 250;

const IGNORED_DIRS: &[&str] = &[
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".gemini",
    ".idea",
    ".vscode",
    "dist",
    "build",
    ".mesh",
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FunnelResult {
    pub exists: bool,
    pub total_matches: usize,
    pub files: Vec<String>,
    pub file_overflow: usize,
    pub matches_preview: Vec<String>,
    pub match_overflow: usize,
}

/// Returns the largest byte index `<= max_bytes` that lies on a UTF-8 char boundary.
pub fn floor_char_boundary(s: &str, max_bytes: usize) -> usize {
    if max_bytes >= s.len() {
        return s.len();
    }
    let mut idx = max_bytes;
    while idx > 0 && !s.is_char_boundary(idx) {
        idx -= 1;
    }
    idx
}

/// Truncate a line to at most `max_bytes` UTF-8 bytes without splitting codepoints.
pub fn truncate_line(line: &str, max_bytes: usize) -> String {
    let total = line.len();
    if total <= max_bytes {
        return line.to_string();
    }
    let cut = floor_char_boundary(line, max_bytes);
    let dropped = total - cut;
    format!("{} ... [truncated {} bytes]", &line[..cut], dropped)
}

/// Simple glob matcher supporting `*` and `?` over filenames (matching fnmatch semantics).
pub fn glob_match(pattern: &str, text: &str) -> bool {
    let p: Vec<char> = pattern.chars().collect();
    let t: Vec<char> = text.chars().collect();
    let (mut pi, mut ti) = (0usize, 0usize);
    let mut star_pi: Option<usize> = None;
    let mut star_ti = 0usize;

    while ti < t.len() {
        if pi < p.len() && (p[pi] == '?' || p[pi] == t[ti]) {
            pi += 1;
            ti += 1;
        } else if pi < p.len() && p[pi] == '*' {
            star_pi = Some(pi);
            star_ti = ti;
            pi += 1;
        } else if let Some(sp) = star_pi {
            pi = sp + 1;
            star_ti += 1;
            ti = star_ti;
        } else {
            return false;
        }
    }
    while pi < p.len() && p[pi] == '*' {
        pi += 1;
    }
    pi == p.len()
}

fn collect_files(root: &Path, glob: Option<&str>, out: &mut Vec<String>) {
    if root.is_file() {
        let name = root.file_name().and_then(|n| n.to_str()).unwrap_or("");
        if glob.map_or(true, |g| glob_match(g, name)) {
            out.push(root.to_string_lossy().into_owned());
        }
        return;
    }
    let Ok(entries) = fs::read_dir(root) else {
        return;
    };
    let mut dirs = Vec::new();
    let mut files = Vec::new();
    for entry in entries.flatten() {
        let path = entry.path();
        let name = entry.file_name();
        let name_str = name.to_string_lossy();
        if path.is_dir() {
            if !IGNORED_DIRS.contains(&name_str.as_ref()) {
                dirs.push(path);
            }
        } else if path.is_file() && glob.map_or(true, |g| glob_match(g, &name_str)) {
            files.push(path);
        }
    }
    files.sort();
    dirs.sort();
    for f in files {
        out.push(f.to_string_lossy().into_owned());
    }
    for d in dirs {
        collect_files(&d, glob, out);
    }
}

/// Single-pass bounded literal search funnel.
pub fn execute_literal_funnel(
    search_path: &Path,
    query: &str,
    glob: Option<&str>,
    max_matches_threshold: usize,
) -> FunnelResult {
    let mut candidates = Vec::new();
    collect_files(search_path, glob, &mut candidates);

    let mut total_matches = 0usize;
    let mut files = Vec::new();
    let mut file_overflow = 0usize;
    let mut matches_preview = Vec::new();
    let mut match_overflow = 0usize;

    for fpath in candidates {
        let Ok(file) = fs::File::open(&fpath) else {
            continue;
        };
        let mut reader = BufReader::new(file);
        let mut buf = Vec::new();
        let mut idx = 0usize;
        let mut file_matched = false;

        loop {
            buf.clear();
            let Ok(n) = reader.read_until(b'\n', &mut buf) else {
                break;
            };
            if n == 0 {
                break;
            }
            idx += 1;
            let raw = String::from_utf8_lossy(&buf);
            let line = raw.trim_end_matches(&['\r', '\n'][..]);
            if line.contains(query) {
                total_matches += 1;
                if !file_matched {
                    file_matched = true;
                    if files.len() < MAX_RESULTS {
                        files.push(fpath.clone());
                    } else {
                        file_overflow += 1;
                    }
                }
                if total_matches <= max_matches_threshold {
                    if matches_preview.len() < MAX_RESULTS {
                        let clean = truncate_line(line, MAX_LINE_WIDTH);
                        matches_preview.push(format!("{fpath}:{idx}:{clean}"));
                    } else {
                        match_overflow += 1;
                    }
                }
            }
        }
    }

    FunnelResult {
        exists: total_matches > 0,
        total_matches,
        files,
        file_overflow,
        matches_preview,
        match_overflow,
    }
}

pub fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 8);
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                out.push_str(&format!("\\u{:04x}", c as u32));
            }
            c => out.push(c),
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    #[test]
    fn test_floor_char_boundary_utf8() {
        let s = "ab😀cd"; // '😀' is 4 bytes at indices 2..6
        assert_eq!(floor_char_boundary(s, 3), 2);
        assert_eq!(floor_char_boundary(s, 6), 6);
        assert_eq!(floor_char_boundary(s, 100), s.len());
    }

    #[test]
    fn test_truncate_line_exact_and_over() {
        let short = "hello";
        assert_eq!(truncate_line(short, 250), "hello");
        let long = "x".repeat(300);
        let out = truncate_line(&long, 250);
        assert!(out.starts_with(&"x".repeat(250)));
        assert!(out.ends_with("[truncated 50 bytes]"));
    }

    #[test]
    fn test_glob_match_patterns() {
        assert!(glob_match("*.py", "search.py"));
        assert!(!glob_match("*.py", "search.pyc"));
        assert!(glob_match("file_?.txt", "file_1.txt"));
        assert!(!glob_match("file_?.txt", "file_10.txt"));
    }

    #[test]
    fn test_execute_literal_funnel_single_pass() {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let dir = std::env::temp_dir().join(format!("bs_rs_test_{nanos}"));
        fs::create_dir_all(&dir).unwrap();
        fs::write(dir.join("a.py"), "alpha\nTARGET_HIT\nbeta\n").unwrap();
        fs::write(dir.join("b.txt"), "TARGET_HIT\n").unwrap();

        let res = execute_literal_funnel(&dir, "TARGET_HIT", Some("*.py"), 50);
        assert!(res.exists);
        assert_eq!(res.total_matches, 1);
        assert_eq!(res.files.len(), 1);
        assert_eq!(res.matches_preview.len(), 1);

        let _ = fs::remove_dir_all(&dir);
    }
}
