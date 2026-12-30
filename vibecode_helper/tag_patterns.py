from dataclasses import dataclass
from functools import lru_cache
import re
from pathlib import Path

from .config import DEFAULT_TAG_PREFIX, sanitize_tag_prefix

_NUMBER_PREFIX_RE = re.compile(r"^\d+\.\s*")
_WHITESPACE_RE = re.compile(r"\s+")
_SUFFIX_RE = re.compile(r"^\.[a-zA-Z0-9_-]+$")
_FORBIDDEN_PATH_CHARS = frozenset(';"\'{}()=<>*?|!@#$%^&`~')
_KNOWN_EXTENSIONLESS = frozenset({
    "dockerfile", "makefile", "procfile", "license", "readme", "gemfile", "rakefile"
})

EMPTY_COMMENT_WRAPPERS = frozenset({
    "", "#", "//", "/**/", "*", "--", ";", "<!---->", '""""""', "''''''"
})


@dataclass(frozen=True)
class TagRegexSet:
    prefix_lower: str
    legacy_marker: re.Pattern
    tag_start: re.Pattern
    tag_file: re.Pattern
    tag_end: re.Pattern
    tag_search: re.Pattern
    tag_replace: re.Pattern
    tag_end_replace: re.Pattern


@lru_cache(maxsize=16)
def get_tag_regex_set(tag_prefix: str = DEFAULT_TAG_PREFIX) -> TagRegexSet:
    clean = sanitize_tag_prefix(tag_prefix)
    esc = re.escape(clean)
    return TagRegexSet(
        prefix_lower=clean.lower(),
        legacy_marker=re.compile(rf"~{esc}\.file:([^~\r\n]+)~", re.IGNORECASE),
        tag_start=re.compile(rf"<{esc}\.start>", re.IGNORECASE),
        tag_file=re.compile(rf"<{esc}\.file:([^>\r\n]+)>", re.IGNORECASE),
        tag_end=re.compile(rf"<{esc}\.end>", re.IGNORECASE),
        tag_search=re.compile(rf"<{esc}\.search>", re.IGNORECASE),
        tag_replace=re.compile(rf"<{esc}\.replace>", re.IGNORECASE),
        tag_end_replace=re.compile(rf"<{esc}\.end_replace>", re.IGNORECASE),
    )


@dataclass(frozen=True)
class SearchReplacePatch:
    search: str
    replace: str


@dataclass(frozen=True)
class ParsedFileOperation:
    rel_path: str
    full_content: str | None = None
    patches: tuple[SearchReplacePatch, ...] = ()

    @property
    def is_diff(self) -> bool:
        return len(self.patches) > 0


def clean_relative_path(raw_path: str) -> str:
    cleaned = raw_path.strip().strip("`'\"")
    cleaned = _NUMBER_PREFIX_RE.sub("", cleaned)
    cleaned = cleaned.strip().strip("`'\"")
    return cleaned.lstrip("/\\")


def looks_like_file_path(candidate: str) -> bool:
    if not candidate or len(candidate) > 260:
        return False
    if any(ch in _FORBIDDEN_PATH_CHARS for ch in candidate):
        return False
    if "  " in candidate or "\t" in candidate:
        return False

    name = Path(candidate).name
    if not name:
        return False
    if name.lower() in _KNOWN_EXTENSIONLESS or name.startswith("."):
        return True

    suffix = Path(name).suffix
    return bool(suffix and 1 <= len(suffix) <= 12 and _SUFFIX_RE.match(suffix))


def is_standalone_tag_line(line: str, pattern: re.Pattern, prefix_lower: str) -> re.Match | None:
    if prefix_lower not in line.lower():
        return None
    match = pattern.search(line)
    if not match:
        return None
    without_tag = pattern.sub("", line).strip()
    compact = _WHITESPACE_RE.sub("", without_tag)
    return match if compact in EMPTY_COMMENT_WRAPPERS else None


def is_start_tag_line(line: str, rx: TagRegexSet) -> bool:
    return is_standalone_tag_line(line, rx.tag_start, rx.prefix_lower) is not None


def is_end_tag_line(line: str, rx: TagRegexSet) -> bool:
    return is_standalone_tag_line(line, rx.tag_end, rx.prefix_lower) is not None


def extract_file_tag_from_line(line: str, rx: TagRegexSet) -> str | None:
    match = is_standalone_tag_line(line, rx.tag_file, rx.prefix_lower)
    if not match:
        return None
    candidate = clean_relative_path(match.group(1))
    return candidate if looks_like_file_path(candidate) else None


def extract_legacy_file_tag_from_line(line: str, rx: TagRegexSet) -> str | None:
    match = is_standalone_tag_line(line, rx.legacy_marker, rx.prefix_lower)
    if not match:
        return None
    candidate = clean_relative_path(match.group(1))
    return candidate if looks_like_file_path(candidate) else None
