import re
from pathlib import Path

from .tree_builder import build_ascii_tree, matches_any_pattern, parse_patterns

INTERNAL_EXCLUDES = ("copies", ".pytest_cache")


def estimate_tokens_smart(text: str) -> tuple[int, int, int]:
    """Оценивает количество токенов с учётом разного веса кириллицы и латиницы/кода."""
    if not text:
        return 0, 0, 0

    cyrillic_chars = len(re.findall(r"[а-яА-ЯёЁ]", text))
    other_chars = len(text) - cyrillic_chars

    tokens = int(round((cyrillic_chars / 2.1) + (other_chars / 3.8)))
    return max(1, tokens), cyrillic_chars, other_chars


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


def _collect_single_preset_parts(
    root_path: Path,
    preset: dict,
    all_global_excludes: list[str],
) -> tuple[bool, str, dict[str, tuple[str, int]], str]:
    """Собирает дерево и словарь {rel_path: (блок_текста, кол_во_строк)} для одного шаблона."""
    start_rel = preset.get("start_path", ".").strip().strip("/\\") or "."
    target_dir = root_path if start_rel == "." else (root_path / start_rel).resolve()

    if root_path not in target_dir.parents and target_dir != root_path:
        return False, f"Стартовый путь выходит за пределы проекта: {start_rel}", {}, ""

    if not target_dir.exists():
        return False, f"Папка не найдена: {start_rel}", {}, ""

    preset_patterns = parse_patterns(preset.get("patterns", ""))
    include_only = bool(preset.get("include_only", False))

    candidates = (
        [target_dir]
        if target_dir.is_file()
        else sorted(p for p in target_dir.rglob("*") if p.is_file())
    )

    files_map: dict[str, tuple[str, int]] = {}
    for file_path in candidates:
        try:
            rel_from_root = file_path.relative_to(root_path).as_posix()
        except ValueError:
            continue

        filename = file_path.name
        if matches_any_pattern(rel_from_root, filename, all_global_excludes):
            continue

        if preset_patterns:
            is_match = matches_any_pattern(rel_from_root, filename, preset_patterns)
            if include_only and not is_match:
                continue
            if not include_only and is_match:
                continue

        try:
            raw_bytes = file_path.read_bytes()
            if b"\x00" in raw_bytes[:4096]:
                continue
            text = raw_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")
        except Exception:
            continue

        block = (
            f"\n\n============= ФАЙЛ: {rel_from_root} =================\n\n"
            f"{text}"
        )
        files_map[rel_from_root] = (block, len(text.splitlines()))

    if not files_map:
        return False, f"По шаблону «{preset['name']}» не найдено ни одного файла.", {}, ""

    tree_str = build_ascii_tree(
        root_path=root_path,
        target_dir=target_dir,
        global_excludes=all_global_excludes,
        preset_patterns=preset_patterns,
        include_only=include_only,
    )
    return True, "", files_map, tree_str


def generate_context_payload(
    project_root: str,
    preset: dict,
    global_excludes: list[str],
    extra_ignore_dir: str | None = None,
) -> tuple[bool, str, dict]:
    """Собирает дерево и содержимое всех подходящих файлов для одного шаблона."""
    root_path = Path(project_root).resolve()
    start_rel = preset.get("start_path", ".").strip().strip("/\\") or "."
    all_excludes = _build_effective_excludes(global_excludes, extra_ignore_dir)

    ok, err_msg, files_map, tree_str = _collect_single_preset_parts(
        root_path, preset, all_excludes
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
) -> tuple[bool, str, dict]:
    """Собирает объединённый контекст по группе шаблонов без дублирования файлов."""
    if not presets:
        return False, "Не выбрано ни одной плашки для группы.", {}

    if len(presets) == 1:
        return generate_context_payload(
            project_root=project_root,
            preset=presets[0],
            global_excludes=global_excludes,
            extra_ignore_dir=extra_ignore_dir,
        )

    root_path = Path(project_root).resolve()
    all_excludes = _build_effective_excludes(global_excludes, extra_ignore_dir)

    merged_files: dict[str, tuple[str, int]] = {}
    tree_sections: list[str] = []
    valid_names: list[str] = []

    for preset in presets:
        ok, _, files_map, tree_str = _collect_single_preset_parts(
            root_path, preset, all_excludes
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
