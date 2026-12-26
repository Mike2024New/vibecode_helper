import re
from pathlib import Path
from loguru import logger


def clean_relative_path(raw_path: str) -> str:
    cleaned = raw_path.strip().strip("`'\"")
    cleaned = re.sub(r"^\d+\.\s*", "", cleaned)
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


def write_code_to_file(project_root: str, rel_path_str: str, content: str) -> tuple[bool, str]:
    target_file = resolve_safe_target(project_root, rel_path_str)
    if not target_file:
        logger.error(f"Блокировка выхода за пределы корня: {rel_path_str}")
        return False, "[ОШИБКА] Путь выходит за пределы папки проекта!"

    try:
        is_new = not target_file.exists()
        old_lines = 0
        old_bytes = 0

        if not is_new:
            old_bytes = target_file.stat().st_size
            try:
                old_lines = len(target_file.read_text(encoding="utf-8", errors="replace").splitlines())
            except Exception:
                old_lines = 0

        target_file.parent.mkdir(parents=True, exist_ok=True)
        with open(target_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)

        new_bytes = target_file.stat().st_size
        new_lines = len(content.splitlines())

        if is_new:
            ui_msg = f"[СОЗДАН] {rel_path_str} ({new_lines} строк, {new_bytes} Б)"
            log_msg = f"CREATED | {rel_path_str} | lines: 0 -> {new_lines} | size: 0B -> {new_bytes}B"
        else:
            ui_msg = f"[ОБНОВЛЁН] {rel_path_str} ({old_lines} -> {new_lines} строк)"
            log_msg = f"UPDATED | {rel_path_str} | lines: {old_lines} -> {new_lines} | size: {old_bytes}B -> {new_bytes}B"

        logger.info(log_msg)
        return True, ui_msg

    except Exception as e:
        logger.exception(f"Ошибка при записи файла {rel_path_str}: {e}")
        return False, f"[ОШИБКА] Не удалось записать файл: {e}"


def delete_file_and_cleanup(project_root: str, target_file: Path, rel_path_str: str) -> tuple[bool, str]:
    try:
        old_bytes = target_file.stat().st_size
        target_file.unlink()

        root_path = Path(project_root).resolve()
        parent = target_file.parent
        while parent != root_path and parent.exists():
            if not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
            else:
                break

        logger.info(f"DELETED | {rel_path_str} | size: {old_bytes}B -> 0B")
        return True, f"[УДАЛЁН] {rel_path_str} (было {old_bytes} Б)"
    except Exception as e:
        logger.exception(f"Ошибка при удалении файла {rel_path_str}: {e}")
        return False, f"[ОШИБКА] Не удалось удалить файл: {e}"
