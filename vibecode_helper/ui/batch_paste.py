from loguru import logger

from ..config import DEFAULT_CORRUPT_MARKERS, DEFAULT_TAG_PREFIX
from ..file_ops import (
    ParsedFileOperation,
    apply_search_replace_to_file,
    extract_tagged_operations_checked,
    write_code_to_file,
)
from ..history import BatchItemSnapshot
from .cursor_toast import show_cursor_toast


def _format_ai_action_hint(reason: str) -> str:
    low = (reason or "").strip().lower()
    if "обрыв" in low or "разметк" in low:
        return "большой нужно поделить на подфайлы"
    if "search" in low or "фрагмент" in low or "не найден" in low or "встречается" in low:
        return "фрагмент search не найден пришли весь файл полностью"
    return reason.strip() if reason.strip() else "ошибка при вставке"


def build_failed_files_report(
    failed_items: list[tuple[str, str]] | list[str], saved_count: int
) -> str:
    if not failed_items:
        return ""

    formatted_lines: list[str] = []
    for entry in failed_items:
        if isinstance(entry, tuple):
            rel_path, raw_reason = entry
            hint = _format_ai_action_hint(raw_reason)
            formatted_lines.append(f"- {rel_path}  - {hint}")
        else:
            formatted_lines.append(f"- {entry}")

    files_lines = "\n".join(formatted_lines)
    header = (
        "Удалось скопировать всё кроме файлов:"
        if saved_count > 0
        else "Не удалось скопировать файлы:"
    )
    return f"{header}\n{files_lines}"


def apply_parsed_operation(
    project_root: str, op: ParsedFileOperation
) -> tuple[bool, str, str, bytes | None]:
    if op.is_diff:
        return apply_search_replace_to_file(project_root, op.rel_path, op.patches)
    return write_code_to_file(project_root, op.rel_path, op.full_content or "")


def _short_error_reason(raw_msg: str) -> str:
    cleaned = raw_msg.strip()
    for prefix in ("[ОШИБКА DIFF]", "[ОШИБКА]"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
    if ":" in cleaned:
        cleaned = cleaned.split(":", 1)[1].strip()
    return cleaned if len(cleaned) <= 28 else cleaned[:25] + "..."


def execute_batch_paste(
    app,
    normalized_clip: str,
    clip_hash: str,
    silent_if_no_marker: bool,
) -> bool:
    """Разбирает и записывает все завершённые блоки (полные и диффы), фиксируя ошибки в дереве пакета."""
    limit = getattr(app, "marker_search_lines", 20)
    corrupt_markers = getattr(app, "corrupt_markers", DEFAULT_CORRUPT_MARKERS)
    tag_prefix = getattr(app, "tag_prefix", DEFAULT_TAG_PREFIX)

    operations, skipped_paths = extract_tagged_operations_checked(
        normalized_clip,
        file_search_window=limit,
        corrupt_markers=corrupt_markers,
        tag_prefix=tag_prefix,
    )

    if not operations and not skipped_paths:
        if not silent_if_no_marker:
            app.show_entry_hint("⚠ В буфере нет тегов старта/конца файла")
            app.log(
                "[ПРЕДУПРЕЖДЕНИЕ] Включён пакетный режим 📦, но в буфере не найдено ни одного "
                "завершённого блока файла!"
            )
            app.history.record(
                action_type="FAILED",
                project_root=app.project_root,
                rel_path="Пакет: сбой парсинга тегов",
                old_bytes=None,
                summary="Не найдено ни одного завершённого блока файла",
            )
            app.render_history_list()
        return False

    batch_snapshots: list[BatchItemSnapshot] = []
    log_lines: list[str] = []
    errors: list[str] = []
    saved_count = 0

    for op in operations:
        success, msg, action_type, old_raw = apply_parsed_operation(app.project_root, op)
        if success:
            saved_count += 1
            batch_snapshots.append(
                BatchItemSnapshot(
                    action_type=action_type,
                    rel_path=op.rel_path,
                    old_bytes=old_raw,
                )
            )
            log_lines.append(f"  • {msg} [чтение мульти 📦]")
        else:
            batch_snapshots.append(
                BatchItemSnapshot(
                    action_type="FAILED",
                    rel_path=op.rel_path,
                    old_bytes=None,
                    reverted=True,
                    error_note=_short_error_reason(msg),
                )
            )
            errors.append(f"  • {msg} [чтение мульти 📦]")

    for bad_path in skipped_paths:
        batch_snapshots.append(
            BatchItemSnapshot(
                action_type="FAILED",
                rel_path=bad_path,
                old_bytes=None,
                reverted=True,
                error_note="обрыв разметки чата",
            )
        )
        errors.append(f"  • [ПРОПУЩЕН ⚠] {bad_path} (обнаружен разрыв разметки чата)")
        logger.warning(f"Пропущен повреждённый блок при пакетной вставке: {bad_path}")

    app._last_clipboard_hash = clip_hash
    app.path_entry.delete(0, "end")
    app.entry_hint_label.configure(text="")

    auto_suffix = " [авто-ловушка ⚡]" if silent_if_no_marker else ""
    failed_entries = [
        (it.rel_path, it.error_note)
        for it in batch_snapshots
        if it.action_type == "FAILED"
    ]
    total_failed = len(failed_entries)
    error_report = build_failed_files_report(failed_entries, saved_count=saved_count)

    if saved_count > 0:
        header = f"[МУЛЬТИ-ВСТАВКА 📦] Обработано файлов: {saved_count}{auto_suffix}"
        if total_failed:
            header += f" | Ошибок: {total_failed}"
        full_log_msg = "\n".join([header] + log_lines + errors)

        app.history.record_batch(
            project_root=app.project_root,
            items=batch_snapshots,
            summary=header,
            error_report=error_report,
        )
        app.render_history_list()
        if hasattr(app, "pulse_paste_buttons"):
            app.pulse_paste_buttons()
        app.log(full_log_msg)
        if total_failed > 0:
            show_cursor_toast(
                app,
                f"Пакет: записано {saved_count} ф., ошибок: {total_failed}",
                level="warning",
                error_report=error_report,
            )
        else:
            show_cursor_toast(
                app,
                f"Пакет: успешно записано файлов — {saved_count}",
                level="success",
            )
    else:
        header = f"[ОШИБКА ПАКЕТА 📦] Не удалось применить ни один файл ({total_failed} шт.){auto_suffix}"
        app.history.record_batch(
            project_root=app.project_root,
            items=batch_snapshots,
            summary=header,
            error_report=error_report,
        )
        app.render_history_list()
        app.log(header + "\n" + "\n".join(errors))
        show_cursor_toast(
            app,
            f"Ошибка пакета: не применено файлов — {total_failed}",
            level="error",
            error_report=error_report,
        )

    return saved_count > 0
