from .config import DEFAULT_TAG_PREFIX
from .tag_patterns import (
    ParsedFileOperation,
    SearchReplacePatch,
    TagRegexSet,
    clean_relative_path,
    extract_file_tag_from_line,
    extract_legacy_file_tag_from_line,
    get_tag_regex_set,
    is_end_tag_line,
    is_standalone_tag_line,
    is_start_tag_line,
    looks_like_file_path,
)

__all__ = [
    "ParsedFileOperation",
    "SearchReplacePatch",
    "clean_relative_path",
    "contains_corrupt_marker",
    "extract_all_tagged_blocks",
    "extract_path_from_code_marker",
    "extract_single_operation_from_marker",
    "extract_tagged_blocks_checked",
    "extract_tagged_operations_checked",
    "looks_like_file_path",
]


def _parse_search_replace_patches(
    body_lines: list[str], rx: TagRegexSet
) -> tuple[bool, tuple[SearchReplacePatch, ...]]:
    patches: list[SearchReplacePatch] = []
    idx = 0
    total = len(body_lines)

    while idx < total:
        line = body_lines[idx]
        if not line.strip():
            idx += 1
            continue

        if is_standalone_tag_line(line, rx.tag_search, rx.prefix_lower) is None:
            return False, ()

        search_start = idx + 1
        replace_idx: int | None = None
        end_replace_idx: int | None = None

        for scan in range(search_start, total):
            cur = body_lines[scan]
            if replace_idx is None:
                if is_standalone_tag_line(cur, rx.tag_replace, rx.prefix_lower) is not None:
                    replace_idx = scan
                elif (
                    is_standalone_tag_line(cur, rx.tag_search, rx.prefix_lower) is not None
                    or is_standalone_tag_line(cur, rx.tag_end_replace, rx.prefix_lower) is not None
                ):
                    return False, ()
            else:
                if is_standalone_tag_line(cur, rx.tag_end_replace, rx.prefix_lower) is not None:
                    end_replace_idx = scan
                    break
                elif (
                    is_standalone_tag_line(cur, rx.tag_search, rx.prefix_lower) is not None
                    or is_standalone_tag_line(cur, rx.tag_replace, rx.prefix_lower) is not None
                ):
                    return False, ()

        if replace_idx is None or end_replace_idx is None:
            return False, ()

        search_text = "\n".join(body_lines[search_start:replace_idx])
        replace_text = "\n".join(body_lines[replace_idx + 1 : end_replace_idx])
        if not search_text.strip():
            return False, ()

        patches.append(SearchReplacePatch(search=search_text, replace=replace_text))
        idx = end_replace_idx + 1

    return (len(patches) > 0), tuple(patches)


def _parse_single_tagged_range(
    lines: list[str],
    start_idx: int,
    end_idx: int,
    file_search_window: int,
    rx: TagRegexSet,
) -> ParsedFileOperation | None:
    file_idx: int | None = None
    detected_path: str | None = None
    search_stop = min(end_idx, start_idx + 1 + max(1, file_search_window))

    for idx in range(start_idx + 1, search_stop):
        candidate = extract_file_tag_from_line(lines[idx], rx)
        if candidate:
            file_idx = idx
            detected_path = candidate
            break

    if file_idx is None or not detected_path:
        return None

    result_lines = [
        lines[idx] for idx in range(start_idx + 1, end_idx) if idx != file_idx
    ]

    has_diff_tags = any(
        is_standalone_tag_line(ln, rx.tag_search, rx.prefix_lower) is not None
        or is_standalone_tag_line(ln, rx.tag_replace, rx.prefix_lower) is not None
        or is_standalone_tag_line(ln, rx.tag_end_replace, rx.prefix_lower) is not None
        for ln in result_lines
    )

    if has_diff_tags:
        ok_patches, patches = _parse_search_replace_patches(result_lines, rx)
        return ParsedFileOperation(rel_path=detected_path, patches=patches) if ok_patches else None

    cleaned_content = "\n".join(result_lines)
    if not cleaned_content.endswith("\n"):
        cleaned_content += "\n"

    return ParsedFileOperation(rel_path=detected_path, full_content=cleaned_content)


def contains_corrupt_marker(code: str, corrupt_markers: list[str] | None) -> bool:
    if not corrupt_markers:
        return False
    lowered_code = code.lower()
    return any(m.strip().lower() in lowered_code for m in corrupt_markers if m.strip())


def _operation_contains_corrupt_marker(
    op: ParsedFileOperation, corrupt_markers: list[str] | None
) -> bool:
    if not corrupt_markers:
        return False
    if op.full_content is not None:
        return contains_corrupt_marker(op.full_content, corrupt_markers)
    return any(
        contains_corrupt_marker(p.search, corrupt_markers)
        or contains_corrupt_marker(p.replace, corrupt_markers)
        for p in op.patches
    )


def _find_matching_end_index(lines: list[str], start_idx: int, rx: TagRegexSet) -> int | None:
    depth = 1
    for scan in range(start_idx + 1, len(lines)):
        if is_start_tag_line(lines[scan], rx):
            depth += 1
        elif is_end_tag_line(lines[scan], rx):
            depth -= 1
            if depth == 0:
                return scan
    return None


def extract_tagged_operations_checked(
    content: str,
    file_search_window: int = 20,
    corrupt_markers: list[str] | None = None,
    tag_prefix: str = DEFAULT_TAG_PREFIX,
) -> tuple[list[ParsedFileOperation], list[str]]:
    rx = get_tag_regex_set(tag_prefix)
    if rx.prefix_lower not in content.lower():
        return [], []

    lines = content.splitlines()
    valid_ops: list[ParsedFileOperation] = []
    skipped_paths: list[str] = []
    cursor = 0

    while cursor < len(lines):
        if not is_start_tag_line(lines[cursor], rx):
            cursor += 1
            continue

        end_idx = _find_matching_end_index(lines, cursor, rx)
        if end_idx is None:
            break

        parsed = _parse_single_tagged_range(lines, cursor, end_idx, file_search_window, rx)
        if parsed is not None:
            if _operation_contains_corrupt_marker(parsed, corrupt_markers):
                skipped_paths.append(parsed.rel_path)
            else:
                valid_ops.append(parsed)

        cursor = end_idx + 1

    return valid_ops, skipped_paths


def extract_tagged_blocks_checked(
    content: str,
    file_search_window: int = 20,
    corrupt_markers: list[str] | None = None,
    tag_prefix: str = DEFAULT_TAG_PREFIX,
) -> tuple[list[tuple[str, str]], list[str]]:
    ops, skipped = extract_tagged_operations_checked(
        content=content,
        file_search_window=file_search_window,
        corrupt_markers=corrupt_markers,
        tag_prefix=tag_prefix,
    )
    full_blocks = [
        (op.rel_path, op.full_content or "")
        for op in ops
        if not op.is_diff and op.full_content is not None
    ]
    return full_blocks, skipped


def extract_all_tagged_blocks(
    content: str,
    file_search_window: int = 20,
    tag_prefix: str = DEFAULT_TAG_PREFIX,
) -> list[tuple[str, str]]:
    valid_blocks, _ = extract_tagged_blocks_checked(
        content=content,
        file_search_window=file_search_window,
        corrupt_markers=None,
        tag_prefix=tag_prefix,
    )
    return valid_blocks


def extract_single_operation_from_marker(
    content: str,
    max_lines: int = 20,
    tag_prefix: str = DEFAULT_TAG_PREFIX,
) -> tuple[ParsedFileOperation | None, str]:
    rx = get_tag_regex_set(tag_prefix)
    if rx.prefix_lower not in content.lower():
        return None, content

    lines = content.splitlines()
    search_limit = min(len(lines), max(1, max_lines))
    trailing_newline = content.endswith("\n")

    start_idx = next((i for i in range(search_limit) if is_start_tag_line(lines[i], rx)), None)
    if start_idx is not None:
        end_idx = _find_matching_end_index(lines, start_idx, rx)
        if end_idx is not None:
            parsed = _parse_single_tagged_range(lines, start_idx, end_idx, max_lines, rx)
            if parsed is not None:
                if not parsed.is_diff and parsed.full_content is not None:
                    code = parsed.full_content
                    if not trailing_newline and code.endswith("\n"):
                        code = code[:-1]
                    parsed = ParsedFileOperation(rel_path=parsed.rel_path, full_content=code)
                return parsed, parsed.full_content or ""

    for idx in range(search_limit):
        candidate = extract_legacy_file_tag_from_line(lines[idx], rx)
        if not candidate:
            continue

        del lines[idx]
        cleaned_content = "\n".join(lines)
        if trailing_newline and not cleaned_content.endswith("\n"):
            cleaned_content += "\n"

        return ParsedFileOperation(rel_path=candidate, full_content=cleaned_content), cleaned_content

    return None, content


def extract_path_from_code_marker(
    content: str,
    max_lines: int = 20,
    tag_prefix: str = DEFAULT_TAG_PREFIX,
) -> tuple[str | None, str]:
    op, fallback_content = extract_single_operation_from_marker(
        content, max_lines=max_lines, tag_prefix=tag_prefix
    )
    if op is None or op.is_diff or op.full_content is None:
        return None, fallback_content
    return op.rel_path, op.full_content
