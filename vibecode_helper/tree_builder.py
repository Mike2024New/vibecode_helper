import fnmatch
import re
from pathlib import Path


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
