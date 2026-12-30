from pathlib import Path
from loguru import logger

from .marker_parser import SearchReplacePatch


def _min_indent_width(lines: list[str]) -> int:
    widths = [
        len(ln) - len(ln.lstrip(" \t"))
        for ln in lines
        if ln.strip()
    ]
    return min(widths) if widths else 0


def _reindent_lines(lines: list[str], delta_spaces: int) -> list[str]:
    if delta_spaces == 0:
        return list(lines)
    adjusted: list[str] = []
    for ln in lines:
        if not ln.strip():
            adjusted.append("")
        elif delta_spaces > 0:
            adjusted.append((" " * delta_spaces) + ln)
        else:
            remove = min(-delta_spaces, len(ln) - len(ln.lstrip(" ")))
            adjusted.append(ln[remove:])
    return adjusted


def find_and_replace_single_patch(
    source_text: str, patch: SearchReplacePatch
) -> tuple[bool, str, str]:
    """
    Применяет один Search/Replace блок к тексту файла:
    1) Сначала ищет точное 1-в-1 совпадение (отклоняя неоднозначность, если совпадений > 1).
    2) Если точного нет — пробует построчный поиск с игнорированием хвостовых пробелов и сдвига отступа.
    """
    search_norm = patch.search.replace("\r\n", "\n")
    replace_norm = patch.replace.replace("\r\n", "\n")

    exact_count = source_text.count(search_norm)
    if exact_count == 1:
        return True, source_text.replace(search_norm, replace_norm, 1), ""
    if exact_count > 1:
        return False, source_text, f"фрагмент search встречается в файле {exact_count} раза (нужно больше контекста)"

    src_lines = source_text.split("\n")
    search_lines = search_norm.split("\n")
    replace_lines = replace_norm.split("\n")

    while search_lines and not search_lines[0].strip():
        search_lines.pop(0)
        if replace_lines and not replace_lines[0].strip():
            replace_lines.pop(0)
    while search_lines and not search_lines[-1].strip():
        search_lines.pop()
        if replace_lines and not replace_lines[-1].strip():
            replace_lines.pop()

    n = len(search_lines)
    if n == 0 or n > len(src_lines):
        return False, source_text, "фрагмент search не найден в файле"

    search_rstrip = [ln.rstrip() for ln in search_lines]
    search_stripped = [ln.strip() for ln in search_lines]
    search_base_indent = _min_indent_width(search_lines)

    rstrip_matches = [
        start
        for start in range(len(src_lines) - n + 1)
        if [ln.rstrip() for ln in src_lines[start : start + n]] == search_rstrip
    ]
    if len(rstrip_matches) == 1:
        pos = rstrip_matches[0]
        merged = src_lines[:pos] + replace_lines + src_lines[pos + n :]
        return True, "\n".join(merged), ""
    if len(rstrip_matches) > 1:
        return False, source_text, f"фрагмент search встречается {len(rstrip_matches)} раза"

    indent_matches = [
        start
        for start in range(len(src_lines) - n + 1)
        if [ln.strip() for ln in src_lines[start : start + n]] == search_stripped
    ]
    if len(indent_matches) == 1:
        pos = indent_matches[0]
        target_indent = _min_indent_width(src_lines[pos : pos + n])
        adjusted_replace = _reindent_lines(replace_lines, target_indent - search_base_indent)
        merged = src_lines[:pos] + adjusted_replace + src_lines[pos + n :]
        return True, "\n".join(merged), ""
    if len(indent_matches) > 1:
        return False, source_text, f"фрагмент search встречается {len(indent_matches)} раза"

    return False, source_text, "фрагмент search не найден в файле"


def apply_patches_to_target_file(
    target_file: Path,
    rel_path_str: str,
    patches: tuple[SearchReplacePatch, ...] | list[SearchReplacePatch],
) -> tuple[bool, str, str, bytes | None]:
    """Атомарно применяет последовательность Search/Replace правок к файлу на диске."""
    if not target_file.exists() or not target_file.is_file():
        return False, f"[ОШИБКА] Файл для точечной правки не найден: {rel_path_str}", "", None

    if not patches:
        return False, f"[ОШИБКА] Пустой список правок для {rel_path_str}", "", None

    try:
        old_raw = target_file.read_bytes()
        old_bytes_len = len(old_raw)
        original_text = old_raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
        old_lines = len(original_text.splitlines())

        working_text = original_text
        for idx, patch in enumerate(patches, start=1):
            ok_patch, working_text, reason = find_and_replace_single_patch(working_text, patch)
            if not ok_patch:
                logger.warning(f"DIFF_REJECTED | {rel_path_str} | блок #{idx}/{len(patches)}: {reason}")
                return False, f"[ОШИБКА DIFF] {rel_path_str} (блок #{idx}/{len(patches)}): {reason}", "", None

        safe_content = working_text.encode("utf-8", errors="replace").decode("utf-8")
        with open(target_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(safe_content)

        new_bytes_len = target_file.stat().st_size
        new_lines = len(working_text.splitlines())
        patch_count = len(patches)

        ui_msg = f"[ДИФФ ⚡{patch_count}] {rel_path_str} ({old_lines} -> {new_lines} строк)"
        log_msg = (
            f"PATCHED ({patch_count} blocks) | {rel_path_str} | "
            f"lines: {old_lines} -> {new_lines} | size: {old_bytes_len}B -> {new_bytes_len}B"
        )
        logger.info(log_msg)
        return True, ui_msg, "UPDATED", old_raw

    except Exception as e:
        logger.exception(f"Ошибка при применении диффа к {rel_path_str}: {e}")
        return False, f"[ОШИБКА] Не удалось применить дифф к {rel_path_str}: {e}", "", None
