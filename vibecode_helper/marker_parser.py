import re
from pathlib import Path

LEGACY_MARKER_REGEX = re.compile(r"~VibeCodeH[ae]lper\.file:([^~\r\n]+)~", re.IGNORECASE)
TAG_START_REGEX = re.compile(r"<VibeCodeH[ae]lper\.start>", re.IGNORECASE)
TAG_FILE_REGEX = re.compile(r"<VibeCodeH[ae]lper\.file:([^>\r\n]+)>", re.IGNORECASE)
TAG_END_REGEX = re.compile(r"<VibeCodeH[ae]lper\.end>", re.IGNORECASE)

_NUMBER_PREFIX_RE = re.compile(r"^\d+\.\s*")
_WHITESPACE_RE = re.compile(r"\s+")
_SUFFIX_RE = re.compile(r"^\.[a-zA-Z0-9_-]+$")
_FORBIDDEN_PATH_CHARS = frozenset(';"\'{}()[]=<>*?|!@#$%^&`~')
_KNOWN_EXTENSIONLESS = frozenset({
    "dockerfile", "makefile", "procfile", "license", "readme", "gemfile", "rakefile"
})

EMPTY_COMMENT_WRAPPERS = frozenset({
    "", "#", "//", "/**/", "*", "--", ";", "<!---->", '""""""', "''''''"
})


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
    if suffix and 1 <= len(suffix) <= 12 and _SUFFIX_RE.match(suffix):
        return True

    return False


def _is_standalone_tag_line(line: str, pattern: re.Pattern) -> re.Match | None:
    """
    Проверяет, является ли строка самостоятельным служебным тегом (окружённым
    только пробелами и синтаксисом комментария языка), а не частью кода/строкового литерала.
    """
    if "VibeCode" not in line and "vibecode" not in line.lower():
        return None

    match = pattern.search(line)
    if not match:
        return None

    without_tag = pattern.sub("", line).strip()
    compact = _WHITESPACE_RE.sub("", without_tag)
    if compact in EMPTY_COMMENT_WRAPPERS:
        return match
    return None


def _is_start_tag_line(line: str) -> bool:
    return _is_standalone_tag_line(line, TAG_START_REGEX) is not None


def _is_end_tag_line(line: str) -> bool:
    return _is_standalone_tag_line(line, TAG_END_REGEX) is not None


def _extract_file_tag_from_line(line: str) -> str | None:
    match = _is_standalone_tag_line(line, TAG_FILE_REGEX)
    if not match:
        return None
    candidate = clean_relative_path(match.group(1))
    return candidate if looks_like_file_path(candidate) else None


def _parse_single_tagged_range(
    lines: list[str], start_idx: int, end_idx: int, file_search_window: int
) -> tuple[str, str] | None:
    """Извлекает (путь, чистый_код) из диапазона строк [start_idx .. end_idx]."""
    file_idx: int | None = None
    detected_path: str | None = None
    search_stop = min(end_idx, start_idx + 1 + max(1, file_search_window))

    for idx in range(start_idx + 1, search_stop):
        candidate = _extract_file_tag_from_line(lines[idx])
        if candidate:
            file_idx = idx
            detected_path = candidate
            break

    if file_idx is None or not detected_path:
        return None

    result_lines = [
        lines[idx]
        for idx in range(start_idx + 1, end_idx)
        if idx != file_idx
    ]

    cleaned_content = "\n".join(result_lines)
    if not cleaned_content.endswith("\n"):
        cleaned_content += "\n"

    return detected_path, cleaned_content


def contains_corrupt_marker(code: str, corrupt_markers: list[str] | None) -> bool:
    """Проверяет, содержит ли блок кода стоп-фразу разрыва разметки чата."""
    if not corrupt_markers:
        return False
    lowered_code = code.lower()
    for marker in corrupt_markers:
        cleaned = marker.strip().lower()
        if cleaned and cleaned in lowered_code:
            return True
    return False


def extract_tagged_blocks_checked(
    content: str,
    file_search_window: int = 20,
    corrupt_markers: list[str] | None = None,
) -> tuple[list[tuple[str, str]], list[str]]:
    """
    Находит в тексте все завершённые блоки start -> file -> end и проверяет их на разрыв разметки.
    Учитывает только самостоятельные строки-теги (с комментарием) и поддерживает вложенность.
    """
    if "vibecode" not in content.lower():
        return [], []

    lines = content.splitlines()
    valid_blocks: list[tuple[str, str]] = []
    skipped_paths: list[str] = []
    cursor = 0
    total = len(lines)

    while cursor < total:
        if not _is_start_tag_line(lines[cursor]):
            cursor += 1
            continue

        start_idx = cursor
        depth = 1
        end_idx: int | None = None

        for scan in range(start_idx + 1, total):
            if _is_start_tag_line(lines[scan]):
                depth += 1
            elif _is_end_tag_line(lines[scan]):
                depth -= 1
                if depth == 0:
                    end_idx = scan
                    break

        if end_idx is None:
            break

        parsed = _parse_single_tagged_range(lines, start_idx, end_idx, file_search_window)
        if parsed is not None:
            rel_path, cleaned_code = parsed
            if contains_corrupt_marker(cleaned_code, corrupt_markers):
                skipped_paths.append(rel_path)
            else:
                valid_blocks.append((rel_path, cleaned_code))

        cursor = end_idx + 1

    return valid_blocks, skipped_paths


def extract_all_tagged_blocks(content: str, file_search_window: int = 20) -> list[tuple[str, str]]:
    """Находит в тексте все завершённые блоки start -> file -> end."""
    valid_blocks, _ = extract_tagged_blocks_checked(
        content=content,
        file_search_window=file_search_window,
        corrupt_markers=None,
    )
    return valid_blocks


def extract_path_from_code_marker(content: str, max_lines: int = 20) -> tuple[str | None, str]:
    """
    Ищет первый завершённый блок start -> file -> end в первых max_lines строках
    (либо устаревший однострочный маркер ~VibeCodeHelper.file:...~).
    """
    if "vibecode" not in content.lower():
        return None, content

    lines = content.splitlines()
    search_limit = min(len(lines), max(1, max_lines))
    trailing_newline = content.endswith("\n")

    start_idx: int | None = None
    for idx in range(search_limit):
        if _is_start_tag_line(lines[idx]):
            start_idx = idx
            break

    if start_idx is not None:
        depth = 1
        end_idx: int | None = None
        for scan in range(start_idx + 1, len(lines)):
            if _is_start_tag_line(lines[scan]):
                depth += 1
            elif _is_end_tag_line(lines[scan]):
                depth -= 1
                if depth == 0:
                    end_idx = scan
                    break

        if end_idx is not None:
            parsed = _parse_single_tagged_range(lines, start_idx, end_idx, max_lines)
            if parsed is not None:
                path, code = parsed
                if not trailing_newline and code.endswith("\n"):
                    code = code[:-1]
                return path, code

    for idx in range(search_limit):
        candidate = _extract_legacy_file_tag_from_line(lines[idx])
        if not candidate:
            continue

        del lines[idx]
        cleaned_content = "\n".join(lines)
        if trailing_newline and not cleaned_content.endswith("\n"):
            cleaned_content += "\n"

        return candidate, cleaned_content

    return None, content


def _extract_legacy_file_tag_from_line(line: str) -> str | None:
    match = _is_standalone_tag_line(line, LEGACY_MARKER_REGEX)
    if not match:
        return None
    candidate = clean_relative_path(match.group(1))
    return candidate if looks_like_file_path(candidate) else None
