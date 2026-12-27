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
