import re
from pathlib import Path
from loguru import logger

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


def _extract_tagged_block(lines: list[str], search_limit: int, trailing_newline: bool) -> tuple[str | None, str] | None:
    """Извлекает блок между <VibeCodeHelper.start> и <VibeCodeHelper.end> с тегом <VibeCodeHelper.file:...>."""
    start_idx: int | None = None
    for idx in range(search_limit):
        if TAG_START_REGEX.search(lines[idx]):
            start_idx = idx
            break

    if start_idx is None:
        return None

    end_idx: int | None = None
    for idx in range(start_idx + 1, len(lines)):
        if TAG_END_REGEX.search(lines[idx]):
            end_idx = idx
            break

    if end_idx is None:
        return None

    file_idx: int | None = None
    detected_path: str | None = None
    file_search_end = min(end_idx, start_idx + 1 + max(1, search_limit))

    for idx in range(start_idx + 1, file_search_end):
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
    if trailing_newline and not cleaned_content.endswith("\n"):
        cleaned_content += "\n"

    return detected_path, cleaned_content


def extract_path_from_code_marker(content: str, max_lines: int = 20) -> tuple[str | None, str]:
    """
    Ищет блок <VibeCodeHelper.start> ... <VibeCodeHelper.file:путь> ... <VibeCodeHelper.end>
    (или устаревший однострочный маркер ~VibeCodeHelper.file:путь~).
    Возвращает (очищенный_путь_или_None, чистый_код_без_тегов_и_внешнего_текста).
    """
    lines = content.splitlines()
    search_limit = min(len(lines), max(1, max_lines))
    trailing_newline = content.endswith("\n")

    tagged = _extract_tagged_block(lines, search_limit, trailing_newline)
    if tagged is not None:
        return tagged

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


def is_clipboard_just_path(clipboard_text: str, rel_path: str) -> bool:
    lines = clipboard_text.strip().splitlines()
    if len(lines) != 1:
        return False

    cleaned_clip = clean_relative_path(lines[0]).replace("\\", "/")
    normalized_target = rel_path.replace("\\", "/")

    return (
        cleaned_clip == normalized_target
        or cleaned_clip.startswith(normalized_target)
    )


def resolve_safe_target(project_root: str, rel_path_str: str) -> Path | None:
    root_path = Path(project_root).resolve()
    target_file = (root_path / rel_path_str).resolve()
    if root_path not in target_file.parents and target_file != root_path:
        return None
    return target_file


def write_code_to_file(
    project_root: str, rel_path_str: str, content: str
) -> tuple[bool, str, str, bytes | None]:
    """
    Записывает текст в файл.
    Возвращает: (успех, сообщение_для_лога, тип_действия, старые_байты_или_None).
    """
    target_file = resolve_safe_target(project_root, rel_path_str)
    if not target_file:
        logger.error(f"Блокировка выхода за пределы корня: {rel_path_str}")
        return False, "[ОШИБКА] Путь выходит за пределы папки проекта!", "", None

    try:
        is_new = not target_file.exists()
        old_lines = 0
        old_bytes_len = 0
        old_raw: bytes | None = None

        if not is_new:
            old_raw = target_file.read_bytes()
            old_bytes_len = len(old_raw)
            try:
                old_lines = len(old_raw.decode("utf-8", errors="replace").splitlines())
            except Exception:
                old_lines = 0

        safe_content = content.encode("utf-8", errors="replace").decode("utf-8")
        target_file.parent.mkdir(parents=True, exist_ok=True)
        with open(target_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(safe_content)

        new_bytes_len = target_file.stat().st_size
        new_lines = len(content.splitlines())

        if is_new:
            action_type = "CREATED"
            ui_msg = f"[СОЗДАН] {rel_path_str} ({new_lines} строк, {new_bytes_len} Б)"
            log_msg = f"CREATED | {rel_path_str} | lines: 0 -> {new_lines} | size: 0B -> {new_bytes_len}B"
        else:
            action_type = "UPDATED"
            ui_msg = f"[ОБНОВЛЁН] {rel_path_str} ({old_lines} -> {new_lines} строк)"
            log_msg = f"UPDATED | {rel_path_str} | lines: {old_lines} -> {new_lines} | size: {old_bytes_len}B -> {new_bytes_len}B"

        logger.info(log_msg)
        return True, ui_msg, action_type, old_raw

    except Exception as e:
        logger.exception(f"Ошибка при записи файла {rel_path_str}: {e}")
        return False, f"[ОШИБКА] Не удалось записать файл: {e}", "", None


def delete_file_and_cleanup(
    project_root: str, target_file: Path, rel_path_str: str
) -> tuple[bool, str, bytes | None]:
    """
    Удаляет файл и пустые родительские директории.
    Возвращает: (успех, сообщение_для_лога, старые_байты).
    """
    try:
        old_raw = target_file.read_bytes()
        old_bytes_len = len(old_raw)
        target_file.unlink()

        root_path = Path(project_root).resolve()
        parent = target_file.parent
        while parent != root_path and parent.exists():
            if not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
            else:
                break

        logger.info(f"DELETED | {rel_path_str} | size: {old_bytes_len}B -> 0B")
        return True, f"[УДАЛЁН] {rel_path_str} (было {old_bytes_len} Б)", old_raw
    except Exception as e:
        logger.exception(f"Ошибка при удалении файла {rel_path_str}: {e}")
        return False, f"[ОШИБКА] Не удалось удалить файл: {e}", None
