import threading
from loguru import logger

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..config import is_frozen_exe
from ..context_builder import estimate_tokens_smart, generate_context_payload
from .prompt_card import format_selected_prompts


def build_context_with_optional_prompts(
    project_root: str,
    preset: dict,
    global_excludes: list[str],
    extra_ignore_dir: str | None,
    include_prompts: bool,
    prompts: list[dict],
) -> tuple[bool, str, dict]:
    """Собирает контекст по пресету и при включённой опции подмешивает активные промпты."""
    ok, payload_or_err, stats = generate_context_payload(
        project_root=project_root,
        preset=preset,
        global_excludes=global_excludes,
        extra_ignore_dir=extra_ignore_dir,
    )
    if not ok:
        return False, payload_or_err, {}

    if include_prompts:
        prompts_block, active_count = format_selected_prompts(prompts)
        if active_count > 0:
            payload_or_err = f"{payload_or_err.rstrip()}\n\n{prompts_block}\n"
            tokens_est, _, _ = estimate_tokens_smart(payload_or_err)
            stats = dict(stats)
            stats["lines"] = len(payload_or_err.splitlines())
            stats["chars"] = len(payload_or_err)
            stats["tokens"] = tokens_est
            stats["prompts_count"] = active_count

    return True, payload_or_err, stats


def compute_presets_stats_async(
    app,
    presets_snapshot: list[dict],
    excludes_snapshot: list[str],
    generation: int,
):
    """Запускает фоновый поток для пересчёта токенов и строк по всем плашкам."""
    root_snapshot = app.project_root
    extra_ignore = app.app_dir.name if is_frozen_exe() else None
    include_prompts = bool(getattr(app, "include_prompts_in_context", False))
    prompts_snapshot = [dict(p) for p in getattr(app, "prompts", [])]

    def worker():
        results: list[tuple[int, str, tuple[str, str]]] = []
        for idx, preset in enumerate(presets_snapshot):
            ok, _, stats = build_context_with_optional_prompts(
                project_root=root_snapshot,
                preset=preset,
                global_excludes=excludes_snapshot,
                extra_ignore_dir=extra_ignore,
                include_prompts=include_prompts,
                prompts=prompts_snapshot,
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
    """Собирает контекст (с промптами при включённом свитче) и копирует как текст или файл."""
    extra_ignore = app.app_dir.name if is_frozen_exe() else None
    include_prompts = bool(getattr(app, "include_prompts_in_context", False))

    success, result_or_err, stats = build_context_with_optional_prompts(
        project_root=app.project_root,
        preset=preset,
        global_excludes=app.global_excludes,
        extra_ignore_dir=extra_ignore,
        include_prompts=include_prompts,
        prompts=getattr(app, "prompts", []),
    )
    if not success:
        return False, result_or_err, ""

    prompts_added = stats.get("prompts_count", 0)
    prompts_suffix = f" + {prompts_added} промпт." if prompts_added else ""

    if as_file:
        ok_file, info_or_err = copy_text_as_file_to_clipboard(
            app.app_dir, preset["name"], result_or_err
        )
        if not ok_file:
            return False, info_or_err, ""

        status_short = f"✔ Файл в буфере: {info_or_err}{prompts_suffix} (~{stats['tokens']} ток.)"
        log_msg = (
            f"[КОНТЕКСТ -> ФАЙЛ] «{preset['name']}» ({info_or_err}){prompts_suffix}: "
            f"{stats['files']} файлов, {stats['lines']} строк (~{stats['tokens']} токенов)"
        )
        logger.info(
            f"CONTEXT_COPIED_AS_FILE | preset='{preset['name']}' | file={info_or_err} | "
            f"files={stats['files']} | lines={stats['lines']} | prompts={prompts_added}"
        )
        return True, status_short, log_msg

    app.clipboard_clear()
    app.clipboard_append(result_or_err)
    app.update()

    status_short = f"✔ Текст в буфере: {stats['files']} ф.{prompts_suffix} (~{stats['tokens']} ток.)"
    log_msg = (
        f"[КОНТЕКСТ -> ТЕКСТ] «{preset['name']}»{prompts_suffix}: {stats['files']} файлов, "
        f"{stats['lines']} строк (~{stats['tokens']} токенов)"
    )
    logger.info(
        f"CONTEXT_COPIED_AS_TEXT | preset='{preset['name']}' | files={stats['files']} | "
        f"lines={stats['lines']} | chars={stats['chars']} | prompts={prompts_added}"
    )
    return True, status_short, log_msg
