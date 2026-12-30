import hashlib
from tkinter import messagebox
from loguru import logger

from ..config import DEFAULT_CORRUPT_MARKERS, DEFAULT_TAG_PREFIX
from ..file_ops import (
    ParsedFileOperation,
    clean_relative_path,
    contains_corrupt_marker,
    delete_file_and_cleanup,
    extract_single_operation_from_marker,
    is_clipboard_just_path,
    looks_like_file_path,
    resolve_safe_target,
)
from .batch_paste import (
    _short_error_reason,
    apply_parsed_operation,
    build_failed_files_report,
    execute_batch_paste,
)
from .cursor_toast import show_cursor_toast, show_duplicate_confirm_toast


def compute_clipboard_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def buffer_contains_any_marker(app, normalized_clip: str) -> bool:
    """Проверяет, есть ли в буфере валидные теги (одиночные или пакетные)."""
    limit = getattr(app, "marker_search_lines", 20)
    tag_prefix = getattr(app, "tag_prefix", DEFAULT_TAG_PREFIX)
    if getattr(app, "is_batch_mode", False):
        from ..file_ops import extract_tagged_operations_checked

        corrupt_markers = getattr(app, "corrupt_markers", DEFAULT_CORRUPT_MARKERS)
        ops, skipped = extract_tagged_operations_checked(
            normalized_clip,
            file_search_window=limit,
            corrupt_markers=corrupt_markers,
            tag_prefix=tag_prefix,
        )
        return bool(ops or skipped)

    op, _ = extract_single_operation_from_marker(
        normalized_clip, max_lines=limit, tag_prefix=tag_prefix
    )
    return op is not None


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


def execute_paste_code(
    app, silent_if_no_marker: bool = False, force_repeat: bool = False
) -> bool:
    """
    Записывает текст или диффы из буфера обмена в целевой файл (или пакет файлов при режиме 📦).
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
    clip_hash = compute_clipboard_hash(normalized_clip)

    if (
        not silent_if_no_marker
        and not force_repeat
        and clip_hash == getattr(app, "_last_clipboard_hash", None)
        and buffer_contains_any_marker(app, normalized_clip)
    ):
        app.log("[INFO] Этот блок уже был применён ранее — запрос повторной вставки.")
        show_duplicate_confirm_toast(
            app,
            on_confirm=lambda: execute_paste_code(
                app, silent_if_no_marker=False, force_repeat=True
            ),
            is_batch=bool(getattr(app, "is_batch_mode", False)),
        )
        return False

    if getattr(app, "is_batch_mode", False):
        return execute_batch_paste(app, normalized_clip, clip_hash, silent_if_no_marker)

    rel_path_str = "" if silent_if_no_marker else clean_relative_path(app.path_entry.get())
    from_marker = False
    parsed_op: ParsedFileOperation | None = None

    if not rel_path_str:
        limit = getattr(app, "marker_search_lines", 20)
        tag_prefix = getattr(app, "tag_prefix", DEFAULT_TAG_PREFIX)
        parsed_op, _ = extract_single_operation_from_marker(
            normalized_clip, max_lines=limit, tag_prefix=tag_prefix
        )
        if parsed_op is None:
            if not silent_if_no_marker:
                app.show_entry_hint(f"⚠ Путь не указан (нет тегов в первых {limit} стр.)")
                app.log(
                    f"[ПРЕДУПРЕЖДЕНИЕ] Поле пути пустое, а блок тегов в первых {limit} строках не найден!"
                )
            return False

        rel_path_str = parsed_op.rel_path
        from_marker = True
    else:
        parsed_op = ParsedFileOperation(rel_path=rel_path_str, full_content=normalized_clip)

    corrupt_markers = getattr(app, "corrupt_markers", DEFAULT_CORRUPT_MARKERS)
    raw_to_check = (
        parsed_op.full_content
        if not parsed_op.is_diff
        else "\n".join(f"{p.search}\n{p.replace}" for p in parsed_op.patches)
    ) or ""
    if contains_corrupt_marker(raw_to_check, corrupt_markers):
        app._last_clipboard_hash = clip_hash
        err_msg = f"[ПРЕДУПРЕЖДЕНИЕ] Файл {rel_path_str} пропущен — обнаружен разрыв разметки чата!"
        report = build_failed_files_report(
            [(rel_path_str, "обрыв разметки чата")], saved_count=0
        )
        app.log(err_msg)
        app.history.record(
            action_type="FAILED",
            project_root=app.project_root,
            rel_path=rel_path_str,
            old_bytes=None,
            summary=err_msg,
            error_report=report,
        )
        app.render_history_list()
        show_cursor_toast(
            app,
            f"Пропущен (обрыв чата): {rel_path_str}",
            level="error",
            error_report=report,
        )
        return False

    if not parsed_op.is_diff and is_clipboard_just_path(parsed_op.full_content or "", rel_path_str):
        if not silent_if_no_marker:
            app.log("[ОШИБКА] В буфере обмена сейчас путь, а не код! Скопируй код файла.")
            logger.warning(f"Попытка вставки пути вместо кода для файла: {rel_path_str}")
        return False

    success, msg, action_type, old_raw = apply_parsed_operation(app.project_root, parsed_op)
    app._last_clipboard_hash = clip_hash

    if success:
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
        show_cursor_toast(app, f"Сохранено: {rel_path_str}", level="success")
    else:
        report = build_failed_files_report(
            [(rel_path_str, _short_error_reason(msg))], saved_count=0
        )
        app.history.record(
            action_type="FAILED",
            project_root=app.project_root,
            rel_path=rel_path_str,
            old_bytes=None,
            summary=msg,
            error_report=report,
        )
        app.render_history_list()
        show_cursor_toast(
            app,
            f"Ошибка вставки: {rel_path_str}",
            level="error",
            error_report=report,
        )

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
