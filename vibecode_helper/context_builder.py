from pathlib import Path

from .token_estimator import estimate_tokens_smart
from .tree_builder import collect_tree_and_files, parse_patterns

__all__ = [
    "FileBlockCache",
    "estimate_tokens_smart",
    "generate_context_payload",
    "generate_group_context_payload",
]

INTERNAL_EXCLUDES = ("copies", ".pytest_cache")

# Кэш прочитанного файла: rel_path -> (блок_текста, кол_во_строк) | None (если бинарный/ошибка)
FileBlockCache = dict[str, tuple[str, int] | None]


def _build_effective_excludes(
    global_excludes: list[str], extra_ignore_dir: str | None = None
) -> list[str]:
    result = list(global_excludes)
    for internal_dir in INTERNAL_EXCLUDES:
        if internal_dir not in result:
            result.append(internal_dir)
    if extra_ignore_dir and extra_ignore_dir not in result:
        result.append(extra_ignore_dir)
    return result


def _read_file_block_cached(
    file_path: Path, rel_from_root: str, file_cache: FileBlockCache
) -> tuple[str, int] | None:
    if rel_from_root in file_cache:
        return file_cache[rel_from_root]

    try:
        raw_bytes = file_path.read_bytes()
        if b"\x00" in raw_bytes[:4096]:
            file_cache[rel_from_root] = None
            return None
        text = raw_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")
    except Exception:
        file_cache[rel_from_root] = None
        return None

    block = (
        f"\n\n============= ФАЙЛ: {rel_from_root} =================\n\n"
        f"{text}"
    )
    entry = (block, len(text.splitlines()))
    file_cache[rel_from_root] = entry
    return entry


def _collect_single_preset_parts(
    root_path: Path,
    preset: dict,
    all_global_excludes: list[str],
    file_cache: FileBlockCache,
) -> tuple[bool, str, dict[str, tuple[str, int]], str]:
    """Собирает дерево и словарь {rel_path: (блок_текста, кол_во_строк)} за один проход ФС."""
    start_rel = preset.get("start_path", ".").strip().strip("/\\") or "."
    target_dir = root_path if start_rel == "." else (root_path / start_rel).resolve()

    if root_path not in target_dir.parents and target_dir != root_path:
        return False, f"Стартовый путь выходит за пределы проекта: {start_rel}", {}, ""

    if not target_dir.exists():
        return False, f"Папка не найдена: {start_rel}", {}, ""

    preset_patterns = parse_patterns(preset.get("patterns", ""))
    include_only = bool(preset.get("include_only", False))

    tree_str, candidate_files = collect_tree_and_files(
        root_path=root_path,
        target_dir=target_dir,
        global_excludes=all_global_excludes,
        preset_patterns=preset_patterns,
        include_only=include_only,
    )

    files_map: dict[str, tuple[str, int]] = {}
    for file_path, rel_from_root in candidate_files:
        block_entry = _read_file_block_cached(file_path, rel_from_root, file_cache)
        if block_entry is not None:
            files_map[rel_from_root] = block_entry

    if not files_map:
        return False, f"По шаблону «{preset['name']}» не найдено ни одного файла.", {}, ""

    return True, "", files_map, tree_str


def generate_context_payload(
    project_root: str,
    preset: dict,
    global_excludes: list[str],
    extra_ignore_dir: str | None = None,
    file_cache: FileBlockCache | None = None,
) -> tuple[bool, str, dict]:
    """Собирает дерево и содержимое всех подходящих файлов для одного шаблона."""
    root_path = Path(project_root).resolve()
    start_rel = preset.get("start_path", ".").strip().strip("/\\") or "."
    all_excludes = _build_effective_excludes(global_excludes, extra_ignore_dir)
    cache = file_cache if file_cache is not None else {}

    ok, err_msg, files_map, tree_str = _collect_single_preset_parts(
        root_path, preset, all_excludes, cache
    )
    if not ok:
        return False, err_msg, {}

    files_count = len(files_map)
    total_code_lines = sum(item[1] for item in files_map.values())
    collected_blocks = [item[0] for item in files_map.values()]

    header = (
        f"КОРНЕВОЙ ПРОЕКТ: {root_path.name}\n"
        f"ШАБЛОН КОНТЕКСТА: {preset['name']} (стартовый путь: {start_rel})\n"
        f"ВСЕГО ФАЙЛОВ: {files_count} | ВСЕГО СТРОК: {total_code_lines}\n\n"
        f"СТРУКТУРА ДИРЕКТОРИИ:\n"
        f"{tree_str}\n"
        f"{'=' * 60}"
    )

    final_payload = header + "".join(collected_blocks) + "\n"
    tokens_est, _, _ = estimate_tokens_smart(final_payload)

    stats = {
        "files": files_count,
        "code_lines": total_code_lines,
        "lines": len(final_payload.splitlines()),
        "chars": len(final_payload),
        "tokens": tokens_est,
    }
    return True, final_payload, stats


def generate_group_context_payload(
    project_root: str,
    presets: list[dict],
    global_excludes: list[str],
    extra_ignore_dir: str | None = None,
    file_cache: FileBlockCache | None = None,
) -> tuple[bool, str, dict]:
    """Собирает объединённый контекст по группе шаблонов без дублирования файлов."""
    if not presets:
        return False, "Не выбрано ни одной плашки для группы.", {}

    cache = file_cache if file_cache is not None else {}

    if len(presets) == 1:
        return generate_context_payload(
            project_root=project_root,
            preset=presets[0],
            global_excludes=global_excludes,
            extra_ignore_dir=extra_ignore_dir,
            file_cache=cache,
        )

    root_path = Path(project_root).resolve()
    all_excludes = _build_effective_excludes(global_excludes, extra_ignore_dir)

    merged_files: dict[str, tuple[str, int]] = {}
    tree_sections: list[str] = []
    valid_names: list[str] = []

    for preset in presets:
        ok, _, files_map, tree_str = _collect_single_preset_parts(
            root_path, preset, all_excludes, cache
        )
        if not ok:
            continue

        valid_names.append(preset["name"])
        start_rel = preset.get("start_path", ".").strip().strip("/\\") or "."
        tree_sections.append(f"[{preset['name']} | путь: {start_rel}]\n{tree_str}")

        for rel_path, block_info in files_map.items():
            if rel_path not in merged_files:
                merged_files[rel_path] = block_info

    if not merged_files:
        return False, "По выбранным шаблонам группы не найдено ни одного файла.", {}

    files_count = len(merged_files)
    total_code_lines = sum(item[1] for item in merged_files.values())
    collected_blocks = [item[0] for item in merged_files.values()]

    header = (
        f"КОРНЕВОЙ ПРОЕКТ: {root_path.name}\n"
        f"ГРУППА ШАБЛОНОВ ({len(valid_names)}): {', '.join(valid_names)}\n"
        f"ВСЕГО УНИКАЛЬНЫХ ФАЙЛОВ: {files_count} | ВСЕГО СТРОК: {total_code_lines}\n\n"
        f"СТРУКТУРЫ ДИРЕКТОРИЙ:\n"
        + "\n\n".join(tree_sections)
        + f"\n{'=' * 60}"
    )

    final_payload = header + "".join(collected_blocks) + "\n"
    tokens_est, _, _ = estimate_tokens_smart(final_payload)

    stats = {
        "files": files_count,
        "code_lines": total_code_lines,
        "lines": len(final_payload.splitlines()),
        "chars": len(final_payload),
        "tokens": tokens_est,
        "presets_count": len(valid_names),
    }
    return True, final_payload, stats
