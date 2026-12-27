import fnmatch
import re
from pathlib import Path

INTERNAL_EXCLUDES = ("copies", "logs", ".pytest_cache")


def estimate_tokens_smart(text: str) -> tuple[int, int, int]:
    """Оценивает количество токенов с учётом разного веса кириллицы и латиницы/кода."""
    if not text:
        return 0, 0, 0

    cyrillic_chars = len(re.findall(r"[а-яА-ЯёЁ]", text))
    other_chars = len(text) - cyrillic_chars

    tokens = int(round((cyrillic_chars / 2.1) + (other_chars / 3.8)))
    return max(1, tokens), cyrillic_chars, other_chars


def parse_patterns(raw_patterns: str) -> list[str]:
    return [p.strip().replace("\\", "/") for p in re.split(r"[,\n;]+", raw_patterns) if p.strip()]


def matches_any_pattern(rel_posix: str, name: str, patterns: list[str]) -> bool:
    for pat in patterns:
        pat_clean = pat.rstrip("/")
        if fnmatch.fnmatch(name, pat_clean) or fnmatch.fnmatch(rel_posix, pat_clean):
            return True
        parts = rel_posix.split("/")
        if any(fnmatch.fnmatch(part, pat_clean) for part in parts):
            return True
    return False


def build_ascii_tree(
    root_path: Path,
    target_dir: Path,
    global_excludes: list[str],
    preset_patterns: list[str],
    include_only: bool,
) -> str:
    """Строит наглядное дерево директории с пометкой [содержимое скрыто] для игнорируемых папок."""
    if target_dir.is_file():
        return f"📄 {target_dir.relative_to(root_path).as_posix()}"

    title = root_path.name if target_dir == root_path else target_dir.relative_to(root_path).as_posix()
    lines = [f"📁 {title}"]

    def walk(current_dir: Path, prefix: str):
        try:
            entries = sorted(
                current_dir.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except PermissionError:
            return

        visible_entries = []
        for entry in entries:
            rel_posix = entry.relative_to(root_path).as_posix()
            name = entry.name

            if entry.is_dir():
                is_ignored_dir = matches_any_pattern(rel_posix, name, global_excludes)
                if not is_ignored_dir and not include_only and preset_patterns:
                    is_ignored_dir = matches_any_pattern(rel_posix, name, preset_patterns)
                visible_entries.append((entry, True, is_ignored_dir))
            else:
                if matches_any_pattern(rel_posix, name, global_excludes):
                    continue
                if preset_patterns:
                    is_match = matches_any_pattern(rel_posix, name, preset_patterns)
                    if include_only and not is_match:
                        continue
                    if not include_only and is_match:
                        continue
                visible_entries.append((entry, False, False))

        total = len(visible_entries)
        for idx, (entry, is_dir, is_ignored_dir) in enumerate(visible_entries):
            is_last = idx == total - 1
            connector = "└── " if is_last else "├── "
            child_prefix = prefix + ("    " if is_last else "│   ")

            if is_dir:
                if is_ignored_dir:
                    lines.append(f"{prefix}{connector}📁 {entry.name} [содержимое скрыто]")
                else:
                    lines.append(f"{prefix}{connector}📁 {entry.name}")
                    walk(entry, child_prefix)
            else:
                lines.append(f"{prefix}{connector}📄 {entry.name}")

    walk(target_dir, "")
    return "\n".join(lines)


def generate_context_payload(
    project_root: str,
    preset: dict,
    global_excludes: list[str],
    extra_ignore_dir: str | None = None,
) -> tuple[bool, str, dict]:
    """Собирает дерево и содержимое всех подходящих файлов для буфера обмена."""
    root_path = Path(project_root).resolve()
    start_rel = preset.get("start_path", ".").strip().strip("/\\") or "."
    target_dir = root_path if start_rel == "." else (root_path / start_rel).resolve()

    if root_path not in target_dir.parents and target_dir != root_path:
        return False, f"Стартовый путь выходит за пределы проекта: {start_rel}", {}

    if not target_dir.exists():
        return False, f"Папка не найдена: {start_rel}", {}

    preset_patterns = parse_patterns(preset.get("patterns", ""))
    include_only = bool(preset.get("include_only", False))

    all_global_excludes = list(global_excludes)
    for internal_dir in INTERNAL_EXCLUDES:
        if internal_dir not in all_global_excludes:
            all_global_excludes.append(internal_dir)

    if extra_ignore_dir and extra_ignore_dir not in all_global_excludes:
        all_global_excludes.append(extra_ignore_dir)

    candidates = [target_dir] if target_dir.is_file() else sorted(p for p in target_dir.rglob("*") if p.is_file())

    collected_blocks: list[str] = []
    files_count = 0
    total_code_lines = 0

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

        files_count += 1
        total_code_lines += len(text.splitlines())

        block = (
            f"\n\n============= ФАЙЛ: {rel_from_root} =================\n\n"
            f"{text}"
        )
        collected_blocks.append(block)

    if not collected_blocks:
        return False, f"По шаблону «{preset['name']}» не найдено ни одного файла.", {}

    tree_str = build_ascii_tree(
        root_path=root_path,
        target_dir=target_dir,
        global_excludes=all_global_excludes,
        preset_patterns=preset_patterns,
        include_only=include_only,
    )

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
