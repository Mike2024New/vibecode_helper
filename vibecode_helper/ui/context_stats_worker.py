import threading

from ..config import is_frozen_exe
from ..context_builder import (
    FileBlockCache,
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
    file_cache: FileBlockCache | None = None,
) -> tuple[bool, str, dict]:
    """Собирает контекст по одному пресету и при включённой опции подмешивает активные промпты."""
    ok, payload_or_err, stats = generate_context_payload(
        project_root=project_root,
        preset=preset,
        global_excludes=global_excludes,
        extra_ignore_dir=extra_ignore_dir,
        file_cache=file_cache,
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
    file_cache: FileBlockCache | None = None,
) -> tuple[bool, str, dict]:
    """Собирает объединённый контекст по группе плашек и при необходимости добавляет промпты."""
    ok, payload_or_err, stats = generate_group_context_payload(
        project_root=project_root,
        presets=presets,
        global_excludes=global_excludes,
        extra_ignore_dir=extra_ignore_dir,
        file_cache=file_cache,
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
    """Запускает фоновый поток для пересчёта статистики с общим кэшем файлов на проход."""
    root_snapshot = app.project_root
    extra_ignore = app.app_dir.name if is_frozen_exe() else None
    include_prompts = bool(getattr(app, "include_prompts_in_context", False))
    prompts_snapshot = [dict(p) for p in getattr(app, "prompts", [])]

    def worker():
        if getattr(app, "_is_closing", False) or generation != app._stats_generation:
            return

        shared_cache: FileBlockCache = {}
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
                file_cache=shared_cache,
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
                file_cache=shared_cache,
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
                    if lbl is not None and lbl.winfo_exists():
                        lbl.configure(text=text, text_color=color)
            if hasattr(app, "group_sum_label") and app.group_sum_label.winfo_exists():
                app.group_sum_label.configure(text=group_summary, text_color=group_color)

        try:
            app.after(0, apply_ui)
        except RuntimeError:
            pass

    threading.Thread(target=worker, daemon=True).start()
