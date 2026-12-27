import threading

from ..config import is_frozen_exe
from ..context_builder import (
    generate_context_payload,
    generate_group_context_payload,
)
from ..token_estimator import estimate_tokens_smart, format_number_spaced
from .prompt_card import format_selected_prompts


def _append_prompts_if_enabled(
    payload: str, stats: dict, include_prompts: bool, prompts: list[dict]
) -> tuple[str, dict]:
    if not include_prompts:
        return payload, stats

    prompts_block, active_count = format_selected_prompts(prompts)
    if active_count <= 0:
        return payload, stats

    merged_payload = f"{payload.rstrip()}\n\n{prompts_block}\n"
    tokens_est, _, _ = estimate_tokens_smart(merged_payload)
    updated_stats = dict(stats)
    updated_stats["lines"] = len(merged_payload.splitlines())
    updated_stats["chars"] = len(merged_payload)
    updated_stats["tokens"] = tokens_est
    updated_stats["prompts_count"] = active_count
    return merged_payload, updated_stats


def build_context_with_optional_prompts(
    project_root: str,
    preset: dict,
    global_excludes: list[str],
    extra_ignore_dir: str | None,
    include_prompts: bool,
    prompts: list[dict],
) -> tuple[bool, str, dict]:
    """Собирает контекст по одному пресету и при включённой опции подмешивает активные промпты."""
    ok, payload_or_err, stats = generate_context_payload(
        project_root=project_root,
        preset=preset,
        global_excludes=global_excludes,
        extra_ignore_dir=extra_ignore_dir,
    )
    if not ok:
        return False, payload_or_err, {}

    final_payload, final_stats = _append_prompts_if_enabled(
        payload_or_err, stats, include_prompts, prompts
    )
    return True, final_payload, final_stats


def build_group_context_with_optional_prompts(
    project_root: str,
    presets: list[dict],
    global_excludes: list[str],
    extra_ignore_dir: str | None,
    include_prompts: bool,
    prompts: list[dict],
) -> tuple[bool, str, dict]:
    """Собирает объединённый контекст по группе плашек и при необходимости добавляет промпты."""
    ok, payload_or_err, stats = generate_group_context_payload(
        project_root=project_root,
        presets=presets,
        global_excludes=global_excludes,
        extra_ignore_dir=extra_ignore_dir,
    )
    if not ok:
        return False, payload_or_err, {}

    final_payload, final_stats = _append_prompts_if_enabled(
        payload_or_err, stats, include_prompts, prompts
    )
    return True, final_payload, final_stats


def compute_presets_stats_async(
    app,
    presets_snapshot: list[dict],
    excludes_snapshot: list[str],
    generation: int,
):
    """Запускает фоновый поток для пересчёта статистики по плашкам и сумме выбранных."""
    root_snapshot = app.project_root
    extra_ignore = app.app_dir.name if is_frozen_exe() else None
    include_prompts = bool(getattr(app, "include_prompts_in_context", False))
    prompts_snapshot = [dict(p) for p in getattr(app, "prompts", [])]

    def worker():
        if getattr(app, "_is_closing", False) or generation != app._stats_generation:
            return

        results: list[tuple[int, str, tuple[str, str]]] = []
        for idx, preset in enumerate(presets_snapshot):
            if getattr(app, "_is_closing", False) or generation != app._stats_generation:
                return
            ok, _, stats = build_context_with_optional_prompts(
                project_root=root_snapshot,
                preset=preset,
                global_excludes=excludes_snapshot,
                extra_ignore_dir=extra_ignore,
                include_prompts=include_prompts,
                prompts=prompts_snapshot,
            )
            if ok:
                tok_fmt = format_number_spaced(stats["tokens"])
                lines_fmt = format_number_spaced(stats["lines"])
                text = f"≈ {tok_fmt} ток. | {lines_fmt} стр."
                color = ("#1565C0", "#64b5f6")
            else:
                text = "0 файлов"
                color = ("#c62828", "#ef5350")
            results.append((idx, text, color))

        selected_presets = [p for p in presets_snapshot if p.get("selected", False)]
        if not selected_presets:
            group_summary = "Группа не выбрана (отметьте плашки галочкой)"
            group_color = ("gray40", "gray65")
        else:
            ok_grp, _, grp_stats = build_group_context_with_optional_prompts(
                project_root=root_snapshot,
                presets=selected_presets,
                global_excludes=excludes_snapshot,
                extra_ignore_dir=extra_ignore,
                include_prompts=include_prompts,
                prompts=prompts_snapshot,
            )
            if ok_grp:
                tok_fmt = format_number_spaced(grp_stats["tokens"])
                lines_fmt = format_number_spaced(grp_stats["lines"])
                group_summary = (
                    f"Выбрано ({len(selected_presets)}): ≈ {tok_fmt} ток. | {lines_fmt} стр."
                )
                group_color = ("#1565C0", "#64b5f6")
            else:
                group_summary = f"Выбрано ({len(selected_presets)}): 0 файлов"
                group_color = ("#c62828", "#ef5350")

        if getattr(app, "_is_closing", False) or generation != app._stats_generation:
            return

        def apply_ui():
            if getattr(app, "_is_closing", False) or generation != app._stats_generation:
                return
            for idx, text, color in results:
                if idx < len(app.preset_stat_labels):
                    lbl = app.preset_stat_labels[idx]
                    if lbl.winfo_exists():
                        lbl.configure(text=text, text_color=color)
            if hasattr(app, "group_sum_label") and app.group_sum_label.winfo_exists():
                app.group_sum_label.configure(text=group_summary, text_color=group_color)

        try:
            app.after(0, apply_ui)
        except RuntimeError:
            pass

    threading.Thread(target=worker, daemon=True).start()
# <VibeCodeHelper.end>
Используйте код с осторожностью.
python
# <VibeCodeHelper.start>
# <VibeCodeHelper.file:vibecode_helper/ui/context_copy.py>
from loguru import logger

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..config import is_frozen_exe
from .context_stats_worker import (
    build_context_with_optional_prompts,
    build_group_context_with_optional_prompts,
)


def _deliver_payload_to_clipboard(
    app,
    title_label: str,
    file_prefix: str,
    payload: str,
    stats: dict,
    as_file: bool,
    is_group: bool = False,
) -> tuple[bool, str, str]:
    prompts_added = stats.get("prompts_count", 0)
    prompts_suffix = f" + {prompts_added} промпт." if prompts_added else ""
    tag = "ГРУППА" if is_group else "КОНТЕКСТ"

    if as_file:
        ok_file, info_or_err = copy_text_as_file_to_clipboard(
            app.app_dir, file_prefix, payload
        )
        if not ok_file:
            return False, info_or_err, ""

        status_short = f"✔ Файл в буфере: {info_or_err}{prompts_suffix} (~{stats['tokens']} ток.)"
        log_msg = (
            f"[{tag} -> ФАЙЛ] «{title_label}» ({info_or_err}){prompts_suffix}: "
            f"{stats['files']} файлов, {stats['lines']} строк (~{stats['tokens']} токенов)"
        )
        logger.info(
            f"CONTEXT_COPIED_AS_FILE | group={is_group} | label='{title_label}' | "
            f"file={info_or_err} | files={stats['files']} | lines={stats['lines']} | prompts={prompts_added}"
        )
        return True, status_short, log_msg

    app.clipboard_clear()
    app.clipboard_append(payload)
    app.update()

    status_short = f"✔ Текст в буфере: {stats['files']} ф.{prompts_suffix} (~{stats['tokens']} ток.)"
    log_msg = (
        f"[{tag} -> ТЕКСТ] «{title_label}»{prompts_suffix}: {stats['files']} файлов, "
        f"{stats['lines']} строк (~{stats['tokens']} токенов)"
    )
    logger.info(
        f"CONTEXT_COPIED_AS_TEXT | group={is_group} | label='{title_label}' | "
        f"files={stats['files']} | lines={stats['lines']} | chars={stats['chars']} | prompts={prompts_added}"
    )
    return True, status_short, log_msg


def execute_preset_copy(app, preset: dict, as_file: bool) -> tuple[bool, str, str]:
    """Собирает контекст по одной плашке и копирует как текст или файл."""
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

    return _deliver_payload_to_clipboard(
        app=app,
        title_label=preset["name"],
        file_prefix=preset["name"],
        payload=result_or_err,
        stats=stats,
        as_file=as_file,
        is_group=False,
    )


def execute_group_copy(app, selected_presets: list[dict], as_file: bool) -> tuple[bool, str, str]:
    """Собирает объединённый контекст по отмеченным плашкам и копирует как текст или файл."""
    if not selected_presets:
        return False, "Отметьте галочкой хотя бы одну плашку!", ""

    extra_ignore = app.app_dir.name if is_frozen_exe() else None
    include_prompts = bool(getattr(app, "include_prompts_in_context", False))

    success, result_or_err, stats = build_group_context_with_optional_prompts(
        project_root=app.project_root,
        presets=selected_presets,
        global_excludes=app.global_excludes,
        extra_ignore_dir=extra_ignore,
        include_prompts=include_prompts,
        prompts=getattr(app, "prompts", []),
    )
    if not success:
        return False, result_or_err, ""

    names_joined = " + ".join(p["name"] for p in selected_presets)
    file_prefix = f"group_{len(selected_presets)}_presets"

    return _deliver_payload_to_clipboard(
        app=app,
        title_label=names_joined,
        file_prefix=file_prefix,
        payload=result_or_err,
        stats=stats,
        as_file=as_file,
        is_group=True,
    )
# <VibeCodeHelper.end>
Используйте код с осторожностью.
python
# <VibeCodeHelper.start>
# <VibeCodeHelper.file:vibecode_helper/ui/context_actions.py>
from .context_copy import execute_group_copy, execute_preset_copy
from .context_stats_worker import (
    build_context_with_optional_prompts,
    build_group_context_with_optional_prompts,
    compute_presets_stats_async,
)

__all__ = [
    "build_context_with_optional_prompts",
    "build_group_context_with_optional_prompts",
    "compute_presets_stats_async",
    "execute_preset_copy",
    "execute_group_copy",
]
