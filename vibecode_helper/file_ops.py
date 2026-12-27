import re
from pathlib import Path
from loguru import logger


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
