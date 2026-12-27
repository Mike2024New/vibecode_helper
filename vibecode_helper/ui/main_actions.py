from tkinter import messagebox
from loguru import logger

from ..file_ops import (
    clean_relative_path,
    delete_file_and_cleanup,
    extract_path_from_code_marker,
    is_clipboard_just_path,
    looks_like_file_path,
    resolve_safe_target,
    write_code_to_file,
)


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


def execute_paste_code(app):
    """Записывает текст из буфера обмена в целевой файл (по полю ввода или по маркеру в коде)."""
    try:
        clipboard_content = app.clipboard_get()
    except Exception:
        app.log("[ОШИБКА] Буфер обмена пуст или содержит не текст.")
        return

    if not clipboard_content.strip():
        app.log("[ОШИБКА] В буфере обмена только пробелы.")
        return

    clipboard_content = clipboard_content.replace("\r\n", "\n")
    rel_path_str = clean_relative_path(app.path_entry.get())
    from_marker = False

    if not rel_path_str:
        limit = getattr(app, "marker_search_lines", 20)
        detected_path, cleaned_code = extract_path_from_code_marker(
            clipboard_content, max_lines=limit
        )
        if not detected_path:
            app.show_entry_hint(f"⚠ Путь не указан (нет маркера в первых {limit} стр.)")
            app.log(
                f"[ПРЕДУПРЕЖДЕНИЕ] Поле пути пустое, а маркер ~VibeCodeHelper.file:...~ "
                f"в первых {limit} строках кода не найден!"
            )
            return

        rel_path_str = detected_path
        clipboard_content = cleaned_code
        from_marker = True

    if is_clipboard_just_path(clipboard_content, rel_path_str):
        app.log("[ОШИБКА] В буфере обмена сейчас путь, а не код! Скопируй код файла.")
        logger.warning(f"Попытка вставки пути вместо кода для файла: {rel_path_str}")
        return

    success, msg, action_type, old_raw = write_code_to_file(
        app.project_root, rel_path_str, clipboard_content
    )
    if success:
        app.path_entry.delete(0, "end")
        app.entry_hint_label.configure(text="")
        if from_marker:
            msg = f"{msg} [по маркеру]"
        app.history.record(
            action_type=action_type,
            project_root=app.project_root,
            rel_path=rel_path_str,
            old_bytes=old_raw,
            summary=msg,
        )
        app.render_history_list()
    app.log(msg)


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
