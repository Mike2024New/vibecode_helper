import re
from pathlib import Path

from .token_estimator import estimate_tokens_smart

# Кэш прочитанного файла: rel_path -> (блок_текста, кол_во_строк) | None (если бинарный/ошибка)
FileBlockCache = dict[str, tuple[str, int] | None]

_TOKEN_SPLIT_RE = re.compile(r"[\s,;()\[\]{}<>\"'`]+")


def read_file_block_cached(
    file_path: Path, rel_from_root: str, file_cache: FileBlockCache
) -> tuple[str, int] | None:
    """Читает текстовый файл с кэшированием и формирует блок контекста."""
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


def extract_existing_files_from_text(
    project_root: str, raw_text: str
) -> list[str]:
    """
    Извлекает из произвольного текста (например, ответа ИИ) все существующие
    внутри project_root относительные пути к файлам без дубликатов.
    """
    if not raw_text or not raw_text.strip():
        return []

    root_path = Path(project_root).resolve()
    found_paths: list[str] = []
    seen: set[str] = set()

    for raw_token in _TOKEN_SPLIT_RE.split(raw_text):
        cleaned = raw_token.strip().rstrip(".:!?")
        cleaned = cleaned.lstrip("/\\").replace("\\", "/")
        if not cleaned or cleaned in (".", ".."):
            continue

        if "://" in cleaned or any(ch in cleaned for ch in '*?"<>|'):
            continue

        try:
            candidate = (root_path / cleaned).resolve()
        except (OSError, ValueError):
            continue

        if root_path not in candidate.parents:
            continue

        try:
            if not candidate.is_file():
                continue
            rel_posix = candidate.relative_to(root_path).as_posix()
        except (OSError, ValueError):
            continue

        if rel_posix not in seen:
            seen.add(rel_posix)
            found_paths.append(rel_posix)

    return found_paths


def generate_specific_files_payload(
    project_root: str,
    rel_paths: list[str],
    file_cache: FileBlockCache | None = None,
) -> tuple[bool, str, dict]:
    """Собирает контекст строго по списку выбранных относительных путей файлов."""
    if not rel_paths:
        return False, "Не найдено ни одного существующего файла.", {}

    root_path = Path(project_root).resolve()
    cache = file_cache if file_cache is not None else {}

    ordered_files: dict[str, tuple[str, int]] = {}
    for rel_str in rel_paths:
        cleaned = rel_str.strip().lstrip("/\\").replace("\\", "/")
        if not cleaned:
            continue
        target_file = (root_path / cleaned).resolve()
        if root_path not in target_file.parents or not target_file.is_file():
            continue

        rel_posix = target_file.relative_to(root_path).as_posix()
        if rel_posix in ordered_files:
            continue

        block_entry = read_file_block_cached(target_file, rel_posix, cache)
        if block_entry is not None:
            ordered_files[rel_posix] = block_entry

    if not ordered_files:
        return False, "Указанные файлы не найдены или являются бинарными.", {}

    files_count = len(ordered_files)
    total_code_lines = sum(item[1] for item in ordered_files.values())
    collected_blocks = [item[0] for item in ordered_files.values()]
    files_list_str = "\n".join(f"• {p}" for p in ordered_files.keys())

    header = (
        f"КОРНЕВОЙ ПРОЕКТ: {root_path.name}\n"
        f"ШАБЛОН КОНТЕКСТА: Точечный выбор файлов ({files_count} шт.)\n"
        f"ВСЕГО ФАЙЛОВ: {files_count} | ВСЕГО СТРОК: {total_code_lines}\n\n"
        f"СПИСОК ФАЙЛОВ:\n"
        f"{files_list_str}\n"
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
