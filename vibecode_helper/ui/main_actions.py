import hashlib
from tkinter import messagebox
from loguru import logger

from ..config import DEFAULT_CORRUPT_MARKERS
from ..file_ops import (
    clean_relative_path,
    contains_corrupt_marker,
    delete_file_and_cleanup,
    extract_path_from_code_marker,
    extract_tagged_blocks_checked,
    is_clipboard_just_path,
    looks_like_file_path,
    resolve_safe_target,
    write_code_to_file,
)
from ..history import BatchItemSnapshot
from .corrupt_dialog import SkippedCorruptFilesDialog


def compute_clipboard_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def fill_path_from_clipboard(app):
    """Подставляет очищенный путь из буфера обмена при клике в поле ввода."""
    try:
        clip = app.clipboard_get()
    except Exception:
        app.show_entry_hint("⚠ Нет пути в буфере")
        return

    lines = [line for line in clip.strip().splitlines() if line.strip()]
    if len(lines) != 1:
        app.show_entry_hint("⚠ Нет пути в буфере")
        return

    cleaned = clean_relative_path(lines[0])
    if looks_like_file_path(cleaned):
        app.path_entry.delete(0, "end")
        app.path_entry.insert(0, cleaned)
        app.entry_hint_label.configure(text="")
    else:
        app.show_entry_hint("⚠ Нет пути в буфере")


def _show_skipped_corrupt_dialog(app, skipped_paths: list[str], saved_count: int):
    if not skipped_paths:
        return
    dlg = SkippedCorruptFilesDialog(app, skipped_paths=skipped_paths, saved_count=saved_count)
    app.wait_window(dlg)


def _execute_batch_paste(app, normalized_clip: str, silent_if_no_marker: bool) -> bool:
    """Разбирает и записывает все неповреждённые завершённые блоки из буфера обмена."""
    limit = getattr(app, "marker_search_lines", 20)
    corrupt_markers = getattr(app, "corrupt_markers", DEFAULT_CORRUPT_MARKERS)

    blocks, skipped_paths = extract_tagged_blocks_checked(
        normalized_clip,
        file_search_window=limit,
        corrupt_markers=corrupt_markers,
    )

    if not blocks and not skipped_paths:
        if not silent_if_no_marker:
            app.show_entry_hint("⚠ В буфере нет тегов старта/конца файла")
            app.log(
                "[ПРЕДУПРЕЖДЕНИЕ] Включён пакетный режим 📦, но в буфере не найдено ни одного "
                "завершённого блока файла!"
            )
        return False

    batch_snapshots: list[BatchItemSnapshot] = []
    log_lines: list[str] = []
    errors: list[str] = []

    for rel_path_str, code_to_write in blocks:
        success, msg, action_type, old_raw = write_code_to_file(
            app.project_root, rel_path_str, code_to_write
        )
        if success:
            batch_snapshots.append(
                BatchItemSnapshot(
                    action_type=action_type,
                    rel_path=rel_path_str,
                    old_bytes=old_raw,
                )
            )
            log_lines.append(f"  • {msg} [чтение мульти 📦]")
        else:
            errors.append(f"  • {msg} ({rel_path_str}) [чтение мульти 📦]")

    for bad_path in skipped_paths:
        errors.append(f"  • [ПРОПУЩЕН ⚠] {bad_path} (обнаружен разрыв разметки чата)")
        logger.warning(f"Пропущен повреждённый блок при пакетной вставке: {bad_path}")

    app._last_clipboard_hash = compute_clipboard_hash(normalized_clip)
    app.path_entry.delete(0, "end")
    app.entry_hint_label.configure(text="")

    auto_suffix = " [авто-ловушка ⚡]" if silent_if_no_marker else ""
    if batch_snapshots:
        header = f"[МУЛЬТИ-ВСТАВКА 📦] Записано файлов: {len(batch_snapshots)}{auto_suffix}"
        if skipped_paths:
            header += f" | Пропущено битых: {len(skipped_paths)}"
        full_log_msg = "\n".join([header] + log_lines + errors)

        app.history.record_batch(
            project_root=app.project_root,
            items=batch_snapshots,
            summary=header,
        )
        app.render_history_list()
        if hasattr(app, "pulse_paste_buttons"):
            app.pulse_paste_buttons()
        app.log(full_log_msg)
    else:
        app.log(
            "[ПРЕДУПРЕЖДЕНИЕ] Ни один файл не записан — во всех блоках обнаружен разрыв разметки:\n"
            + "\n".join(errors)
        )

    if skipped_paths:
        _show_skipped_corrupt_dialog(app, skipped_paths, saved_count=len(batch_snapshots))

    return bool(batch_snapshots)


def execute_paste_code(app, silent_if_no_marker: bool = False) -> bool:
    """
    Записывает текст из буфера обмена в целевой файл (или пакет файлов при включённом режиме 📦).
    В режиме silent_if_no_marker (для авто-ловушки) тихо игнорирует буфер без тегов.
    """
    try:
        clipboard_content = app.clipboard_get()
    except Exception:
        if not silent_if_no_marker:
            app.log("[ОШИБКА] Буфер обмена пуст или содержит не текст.")
        return False

    if not clipboard_content.strip():
        if not silent_if_no_marker:
            app.log("[ОШИБКА] В буфере обмена только пробелы.")
        return False

    normalized_clip = clipboard_content.replace("\r\n", "\n")

    if getattr(app, "is_batch_mode", False):
        return _execute_batch_paste(app, normalized_clip, silent_if_no_marker)

    rel_path_str = "" if silent_if_no_marker else clean_relative_path(app.path_entry.get())
    from_marker = False

    if not rel_path_str:
        limit = getattr(app, "marker_search_lines", 20)
        detected_path, cleaned_code = extract_path_from_code_marker(
            normalized_clip, max_lines=limit
        )
        if not detected_path:
            if not silent_if_no_marker:
                app.show_entry_hint(f"⚠ Путь не указан (нет тегов в первых {limit} стр.)")
                app.log(
                    f"[ПРЕДУПРЕЖДЕНИЕ] Поле пути пустое, а блок тегов в первых {limit} строках не найден!"
                )
            return False

        rel_path_str = detected_path
        code_to_write = cleaned_code
        from_marker = True
    else:
        code_to_write = normalized_clip

    corrupt_markers = getattr(app, "corrupt_markers", DEFAULT_CORRUPT_MARKERS)
    if contains_corrupt_marker(code_to_write, corrupt_markers):
        app._last_clipboard_hash = compute_clipboard_hash(normalized_clip)
        app.log(
            f"[ПРЕДУПРЕЖДЕНИЕ] Файл {rel_path_str} пропущен — обнаружен разрыв разметки чата!"
        )
        _show_skipped_corrupt_dialog(app, [rel_path_str], saved_count=0)
        return False

    if is_clipboard_just_path(code_to_write, rel_path_str):
        if not silent_if_no_marker:
            app.log("[ОШИБКА] В буфере обмена сейчас путь, а не код! Скопируй код файла.")
            logger.warning(f"Попытка вставки пути вместо кода для файла: {rel_path_str}")
        return False

    success, msg, action_type, old_raw = write_code_to_file(
        app.project_root, rel_path_str, code_to_write
    )
    if success:
        app._last_clipboard_hash = compute_clipboard_hash(normalized_clip)
        app.path_entry.delete(0, "end")
        app.entry_hint_label.configure(text="")
        if silent_if_no_marker:
            msg = f"{msg} [авто-ловушка ⚡]"
        elif from_marker:
            msg = f"{msg} [по маркеру]"

        app.history.record(
            action_type=action_type,
            project_root=app.project_root,
            rel_path=rel_path_str,
            old_bytes=old_raw,
            summary=msg,
        )
        app.render_history_list()
        if hasattr(app, "pulse_paste_buttons"):
            app.pulse_paste_buttons()

    app.log(msg)
    return success


def execute_delete_file(app):
    """Запрашивает подтверждение и удаляет файл с зачисткой пустых папок."""
    rel_path_str = clean_relative_path(app.path_entry.get())
    if not rel_path_str:
        app.log("[ОШИБКА] Укажите путь к файлу для удаления!")
        return

    target_file = resolve_safe_target(app.project_root, rel_path_str)
    if not target_file:
        app.log("[ОШИБКА] Путь выходит за пределы папки проекта!")
        return

    if not target_file.exists() or not target_file.is_file():
        app.log(f"[ОШИБКА] Файл не найден: {rel_path_str}")
        logger.warning(f"Попытка удаления несуществующего файла: {rel_path_str}")
        return

    if app.is_pinned:
        app.attributes("-topmost", False)

    confirm = messagebox.askyesno(
        title="Подтверждение удаления",
        message=f"Точно ли удалить файл?\n\n{rel_path_str}",
        icon="warning",
    )

    if app.is_pinned:
        app.attributes("-topmost", True)

    if not confirm:
        app.log(f"[ОТМЕНА] Удаление отменено: {rel_path_str}")
        return

    success, msg, old_raw = delete_file_and_cleanup(
        app.project_root, target_file, rel_path_str
    )
    if success:
        app.path_entry.delete(0, "end")
        app.history.record(
            action_type="DELETED",
            project_root=app.project_root,
            rel_path=rel_path_str,
            old_bytes=old_raw,
            summary=msg,
        )
        app.render_history_list()
    app.log(msg)
