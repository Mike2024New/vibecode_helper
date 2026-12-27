import fnmatch
import re
from pathlib import Path

_PATTERN_SPLIT_RE = re.compile(r"[,\n;]+")


def parse_patterns(raw_patterns: str) -> list[str]:
    return [
        p.strip().replace("\\", "/")
        for p in _PATTERN_SPLIT_RE.split(raw_patterns)
        if p.strip()
    ]


def compile_patterns(patterns: list[str]) -> tuple[re.Pattern, ...]:
    """Предкомпилирует список glob-масок в кортеж регулярных выражений."""
    compiled: list[re.Pattern] = []
    for pat in patterns:
        pat_clean = pat.rstrip("/")
        if pat_clean:
            compiled.append(re.compile(fnmatch.translate(pat_clean)))
    return tuple(compiled)


def _matches_compiled(
    rel_posix: str, name: str, compiled_patterns: tuple[re.Pattern, ...]
) -> bool:
    if not compiled_patterns:
        return False
    parts = rel_posix.split("/") if "/" in rel_posix else (name,)
    for regex in compiled_patterns:
        if regex.match(name) or regex.match(rel_posix):
            return True
        for part in parts:
            if regex.match(part):
                return True
    return False


def matches_any_pattern(rel_posix: str, name: str, patterns: list[str]) -> bool:
    return _matches_compiled(rel_posix, name, compile_patterns(patterns))


def collect_tree_and_files(
    root_path: Path,
    target_dir: Path,
    global_excludes: list[str],
    preset_patterns: list[str],
    include_only: bool,
) -> tuple[str, list[tuple[Path, str]]]:
    """
    За один проход по файловой системе строит ASCII-дерево и возвращает список
    подходящих файлов [(abs_path, rel_posix), ...], не заходя внутрь скрытых папок.
    """
    compiled_global = compile_patterns(global_excludes)
    compiled_preset = compile_patterns(preset_patterns)

    if target_dir.is_file():
        rel_posix = target_dir.relative_to(root_path).as_posix()
        name = target_dir.name
        if _matches_compiled(rel_posix, name, compiled_global):
            return f"📄 {rel_posix}", []
        if compiled_preset:
            is_match = _matches_compiled(rel_posix, name, compiled_preset)
            if (include_only and not is_match) or (not include_only and is_match):
                return f"📄 {rel_posix}", []
        return f"📄 {rel_posix}", [(target_dir, rel_posix)]

    title = (
        root_path.name
        if target_dir == root_path
        else target_dir.relative_to(root_path).as_posix()
    )
    lines = [f"📁 {title}"]
    matched_files: list[tuple[Path, str]] = []

    def walk(current_dir: Path, prefix: str):
        try:
            entries = sorted(
                current_dir.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except PermissionError:
            return

        visible_entries: list[tuple[Path, str, bool, bool]] = []
        for entry in entries:
            rel_posix = entry.relative_to(root_path).as_posix()
            name = entry.name

            if entry.is_dir():
                is_ignored_dir = _matches_compiled(rel_posix, name, compiled_global)
                if not is_ignored_dir and not include_only and compiled_preset:
                    is_ignored_dir = _matches_compiled(rel_posix, name, compiled_preset)
                visible_entries.append((entry, rel_posix, True, is_ignored_dir))
            else:
                if _matches_compiled(rel_posix, name, compiled_global):
                    continue
                if compiled_preset:
                    is_match = _matches_compiled(rel_posix, name, compiled_preset)
                    if include_only and not is_match:
                        continue
                    if not include_only and is_match:
                        continue
                visible_entries.append((entry, rel_posix, False, False))

        total = len(visible_entries)
        for idx, (entry, rel_posix, is_dir, is_ignored_dir) in enumerate(visible_entries):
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
                matched_files.append((entry, rel_posix))

    walk(target_dir, "")
    return "\n".join(lines), matched_files


def build_ascii_tree(
    root_path: Path,
    target_dir: Path,
    global_excludes: list[str],
    preset_patterns: list[str],
    include_only: bool,
) -> str:
    """Строит наглядное дерево директории с пометкой [содержимое скрыто] для игнорируемых папок."""
    tree_str, _ = collect_tree_and_files(
        root_path=root_path,
        target_dir=target_dir,
        global_excludes=global_excludes,
        preset_patterns=preset_patterns,
        include_only=include_only,
    )
    return tree_str
