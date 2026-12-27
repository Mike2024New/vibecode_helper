import threading
from loguru import logger

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..config import is_frozen_exe
from ..context_builder import generate_context_payload


def compute_presets_stats_async(app, presets_snapshot: list[dict], excludes_snapshot: list[str], generation: int):
    """Запускает фоновый поток для пересчёта токенов и строк по всем плашкам."""
    root_snapshot = app.project_root
    extra_ignore = app.app_dir.name if is_frozen_exe() else None

    def worker():
        results: list[tuple[int, str, tuple[str, str]]] = []
        for idx, preset in enumerate(presets_snapshot):
            ok, _, stats = generate_context_payload(
                project_root=root_snapshot,
                preset=preset,
                global_excludes=excludes_snapshot,
                extra_ignore_dir=extra_ignore,
            )
            if ok:
                tok_fmt = f"{stats['tokens']:,}".replace(",", " ")
                lines_fmt = f"{stats['lines']:,}".replace(",", " ")
                text = f"≈ {tok_fmt} ток. | {lines_fmt} стр."
                color = ("#1565C0", "#64b5f6")
            else:
                text = "0 файлов"
                color = ("#c62828", "#ef5350")
            results.append((idx, text, color))

        def apply_ui():
            if generation != app._stats_generation:
                return
            for idx, text, color in results:
                if idx < len(app.preset_stat_labels):
                    lbl = app.preset_stat_labels[idx]
                    if lbl.winfo_exists():
                        lbl.configure(text=text, text_color=color)

        app.after(0, apply_ui)

    threading.Thread(target=worker, daemon=True).start()


def execute_preset_copy(app, preset: dict, as_file: bool) -> tuple[bool, str, str]:
    """Собирает контекст и копирует его в буфер как текст или как файл."""
    extra_ignore = app.app_dir.name if is_frozen_exe() else None
    success, result_or_err, stats = generate_context_payload(
        project_root=app.project_root,
        preset=preset,
        global_excludes=app.global_excludes,
        extra_ignore_dir=extra_ignore,
    )
    if not success:
        return False, result_or_err, ""

    if as_file:
        ok_file, info_or_err = copy_text_as_file_to_clipboard(
            app.app_dir, preset["name"], result_or_err
        )
        if not ok_file:
            return False, info_or_err, ""

        status_short = f"✔ Файл в буфере: {info_or_err} (~{stats['tokens']} ток.)"
        log_msg = (
            f"[КОНТЕКСТ -> ФАЙЛ] «{preset['name']}» ({info_or_err}): "
            f"{stats['files']} файлов, {stats['lines']} строк (~{stats['tokens']} токенов)"
        )
        logger.info(
            f"CONTEXT_COPIED_AS_FILE | preset='{preset['name']}' | file={info_or_err} | "
            f"files={stats['files']} | lines={stats['lines']}"
        )
        return True, status_short, log_msg

    app.clipboard_clear()
    app.clipboard_append(result_or_err)
    app.update()

    status_short = f"✔ Текст в буфере: {stats['files']} ф. (~{stats['tokens']} ток.)"
    log_msg = (
        f"[КОНТЕКСТ -> ТЕКСТ] «{preset['name']}»: {stats['files']} файлов, "
        f"{stats['lines']} строк (~{stats['tokens']} токенов)"
    )
    logger.info(
        f"CONTEXT_COPIED_AS_TEXT | preset='{preset['name']}' | files={stats['files']} | "
        f"lines={stats['lines']} | chars={stats['chars']}"
    )
    return True, status_short, log_msg
