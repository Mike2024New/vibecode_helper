import re
from pathlib import Path

LEGACY_MARKER_REGEX = re.compile(r"~VibeCodeH[ae]lper\.file:([^~\r\n]+)~", re.IGNORECASE)
TAG_START_REGEX = re.compile(r"<VibeCodeH[ae]lper\.start>", re.IGNORECASE)
TAG_FILE_REGEX = re.compile(r"<VibeCodeH[ae]lper\.file:([^>\r\n]+)>", re.IGNORECASE)
TAG_END_REGEX = re.compile(r"<VibeCodeH[ae]lper\.end>", re.IGNORECASE)

EMPTY_COMMENT_WRAPPERS = {
    "", "#", "//", "/**/", "*", "--", ";", "<!---->", '""""""', "''''''"
}


def clean_relative_path(raw_path: str) -> str:
    cleaned = raw_path.strip().strip("`'\"")
    cleaned = re.sub(r"^\d+\.\s*", "", cleaned)
    cleaned = cleaned.strip().strip("`'\"")
    return cleaned.lstrip("/\\")


def looks_like_file_path(candidate: str) -> bool:
    if not candidate or len(candidate) > 260:
        return False

    forbidden_chars = set(';"\'{}()[]=<>*?|!@#$%^&`~')
    if any(ch in forbidden_chars for ch in candidate):
        return False

    if "  " in candidate or "\t" in candidate:
        return False

    name = Path(candidate).name
    if not name:
        return False

    known_extensionless = {
        "dockerfile", "makefile", "procfile", "license", "readme", "gemfile", "rakefile"
    }
    if name.lower() in known_extensionless or name.startswith("."):
        return True

    suffix = Path(name).suffix
    if suffix and 1 <= len(suffix) <= 12 and re.match(r"^\.[a-zA-Z0-9_-]+$", suffix):
        return True

    return False


def _strip_tag_from_line(line: str, pattern: re.Pattern) -> tuple[bool, str]:
    """Удаляет служебный тег из строки. Возвращает (удалять_ли_строку_целиком, остаток_строки)."""
    without_tag = pattern.sub("", line).strip()
    compact = re.sub(r"\s+", "", without_tag)
    if compact in EMPTY_COMMENT_WRAPPERS:
        return True, ""
    return False, without_tag


def _parse_single_tagged_range(
    lines: list[str], start_idx: int, end_idx: int, file_search_window: int
) -> tuple[str, str] | None:
    """Извлекает (путь, чистый_код) из диапазона строк [start_idx .. end_idx]."""
    file_idx: int | None = None
    detected_path: str | None = None
    search_stop = min(end_idx, start_idx + 1 + max(1, file_search_window))

    for idx in range(start_idx + 1, search_stop):
        match = TAG_FILE_REGEX.search(lines[idx])
        if not match:
            continue
        candidate = clean_relative_path(match.group(1))
        if looks_like_file_path(candidate):
            file_idx = idx
            detected_path = candidate
            break

    if file_idx is None or not detected_path:
        return None

    result_lines: list[str] = []

    drop_start, start_leftover = _strip_tag_from_line(lines[start_idx], TAG_START_REGEX)
    if not drop_start:
        result_lines.append(start_leftover)

    for idx in range(start_idx + 1, end_idx):
        if idx == file_idx:
            drop_file, file_leftover = _strip_tag_from_line(lines[idx], TAG_FILE_REGEX)
            if not drop_file:
                result_lines.append(file_leftover)
        else:
            result_lines.append(lines[idx])

    drop_end, end_leftover = _strip_tag_from_line(lines[end_idx], TAG_END_REGEX)
    if not drop_end:
        result_lines.append(end_leftover)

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
    Возвращает: (валидные_блоки [(rel_path, code)], список_пропущенных_путей).
    """
    lines = content.splitlines()
    valid_blocks: list[tuple[str, str]] = []
    skipped_paths: list[str] = []
    cursor = 0
    total = len(lines)

    while cursor < total:
        if not TAG_START_REGEX.search(lines[cursor]):
            cursor += 1
            continue

        start_idx = cursor
        end_idx: int | None = None
        for scan in range(start_idx + 1, total):
            if TAG_END_REGEX.search(lines[scan]):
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
    """
    Находит в тексте все завершённые блоки start -> file -> end.
    Возвращает список кортежей (rel_path, cleaned_code).
    """
    valid_blocks, _ = extract_tagged_blocks_checked(
        content=content,
        file_search_window=file_search_window,
        corrupt_markers=None,
    )
    return valid_blocks


def extract_path_from_code_marker(content: str, max_lines: int = 20) -> tuple[str | None, str]:
    """
    Ищет первый блок start -> file -> end (или устаревший однострочный маркер).
    Для одиночного файла берёт самый последний закрывающий тег в тексте, чтобы не обрываться
    на строковых литералах с упоминанием тега внутри кода.
    """
    lines = content.splitlines()
    search_limit = min(len(lines), max(1, max_lines))
    trailing_newline = content.endswith("\n")

    start_idx: int | None = None
    for idx in range(search_limit):
        if TAG_START_REGEX.search(lines[idx]):
            start_idx = idx
            break

    if start_idx is not None:
        end_idx: int | None = None
        for scan in range(len(lines) - 1, start_idx, -1):
            if TAG_END_REGEX.search(lines[scan]):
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
        match = LEGACY_MARKER_REGEX.search(lines[idx])
        if not match:
            continue

        candidate = clean_relative_path(match.group(1))
        if not looks_like_file_path(candidate):
            continue

        drop_line, leftover = _strip_tag_from_line(lines[idx], LEGACY_MARKER_REGEX)
        if drop_line:
            del lines[idx]
        else:
            lines[idx] = leftover

        cleaned_content = "\n".join(lines)
        if trailing_newline and not cleaned_content.endswith("\n"):
            cleaned_content += "\n"

        return candidate, cleaned_content

    return None, content
