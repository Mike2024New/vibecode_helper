import hashlib
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable
from loguru import logger

from .stt_manifest import (
    BUILTIN_STT_MODELS,
    DEFAULT_VERIFY_SHA256,
    HF_BASE_URL,
    MANIFEST_FILENAME,
    ModelInstallState,
    STTModelSpec,
    get_model_install_state,
    load_stt_manifest_with_options,
    load_stt_models_manifest,
    save_stt_manifest_verify_flag,
)

__all__ = [
    "BUILTIN_STT_MODELS",
    "DEFAULT_VERIFY_SHA256",
    "HF_BASE_URL",
    "MANIFEST_FILENAME",
    "ModelInstallState",
    "STTModelSpec",
    "compute_file_sha256",
    "download_stt_model",
    "get_model_install_state",
    "load_stt_manifest_with_options",
    "load_stt_models_manifest",
    "save_stt_manifest_verify_flag",
]

TEXT_EXTENSIONS = frozenset({".txt", ".yaml", ".yml", ".json", ".md"})


def compute_file_sha256(file_path: Path, normalize_crlf: bool = False) -> str:
    """Вычисляет SHA-256 хеш файла потоково без загрузки всего файла в ОЗУ."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            if normalize_crlf:
                chunk = chunk.replace(b"\n", b"\r\n")
            hasher.update(chunk)
    return hasher.hexdigest().lower()


def _verify_file_sha256(file_path: Path, expected_sha256: str) -> tuple[bool, str]:
    expected = expected_sha256.strip().lower()
    actual = compute_file_sha256(file_path, normalize_crlf=False)
    if actual == expected:
        return True, actual

    if file_path.suffix.lower() in TEXT_EXTENSIONS:
        actual_crlf = compute_file_sha256(file_path, normalize_crlf=True)
        if actual_crlf == expected:
            return True, actual

    return False, actual


def _download_single_file_resumable(
    url: str,
    dest_path: Path,
    expected_sha256: str | None,
    cancel_event: threading.Event,
    on_bytes_progress: Callable[[int, int], None],
    base_downloaded: int,
    estimated_total_all: int,
    timeout: float = 20.0,
) -> tuple[bool, str, int]:
    """Скачивает один файл во временный .part с поддержкой HTTP Range-докачки и опциональной проверкой SHA-256."""
    if dest_path.is_file() and dest_path.stat().st_size > 0:
        if expected_sha256:
            ok_hash, actual = _verify_file_sha256(dest_path, expected_sha256)
            if not ok_hash:
                logger.warning(f"Файл {dest_path.name} имеет неверный SHA-256 ({actual}), перекачиваем.")
                dest_path.unlink(missing_ok=True)
            else:
                return True, "", dest_path.stat().st_size
        else:
            return True, "", dest_path.stat().st_size

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_name(dest_path.name + ".part")
    existing_offset = part_path.stat().st_size if part_path.is_file() else 0

    headers = {"User-Agent": "VibeCodeHelper/1.5 (https://github.com)"}
    hf_token = (os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN") or "").strip()
    if hf_token:
        headers["Authorization"] = f"Bearer {hf_token}"
    if existing_offset > 0:
        headers["Range"] = f"bytes={existing_offset}-"

    req = urllib.request.Request(url, headers=headers)
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code == 416 and part_path.is_file() and part_path.stat().st_size > 0:
            if expected_sha256:
                ok_hash, _ = _verify_file_sha256(part_path, expected_sha256)
                if not ok_hash:
                    part_path.unlink(missing_ok=True)
                    return False, f"Повреждённый кэш {dest_path.name} очищен, нажмите скачать заново.", 0
            part_path.replace(dest_path)
            return True, "", dest_path.stat().st_size
        return False, f"HTTP ошибка {e.code} при загрузке {dest_path.name}", existing_offset
    except Exception as e:
        return False, f"Сбой сети ({dest_path.name}): {e}", existing_offset

    status_code = getattr(resp, "status", 200)
    content_length = int(resp.headers.get("Content-Length") or 0)

    if existing_offset > 0 and status_code != 206:
        existing_offset = 0
        file_mode = "wb"
    else:
        file_mode = "ab" if existing_offset > 0 else "wb"

    file_total = existing_offset + content_length if content_length > 0 else 0
    current_total_all = max(estimated_total_all, base_downloaded + file_total)
    downloaded_in_file = existing_offset

    try:
        with resp, open(part_path, file_mode) as out_f:
            while True:
                if cancel_event.is_set():
                    return False, "Загрузка поставлена на паузу (можно продолжить позже).", downloaded_in_file

                chunk = resp.read(128 * 1024)
                if not chunk:
                    break
                out_f.write(chunk)
                downloaded_in_file += len(chunk)
                on_bytes_progress(
                    base_downloaded + downloaded_in_file,
                    max(current_total_all, base_downloaded + downloaded_in_file),
                )
    except Exception as e:
        return (
            False,
            f"Соединение прервано ({dest_path.name}): {e}. Нажмите «Продолжить» для докачки.",
            downloaded_in_file,
        )

    if expected_sha256:
        ok_hash, actual_hash = _verify_file_sha256(part_path, expected_sha256)
        if not ok_hash:
            logger.error(
                f"SHA-256 MISMATCH для {dest_path.name}: получено {actual_hash}, ожидалось {expected_sha256}"
            )
            part_path.unlink(missing_ok=True)
            return (
                False,
                f"SHA-256 не совпал ({dest_path.name}): получено {actual_hash[:10]}… != {expected_sha256[:10]}…",
                0,
            )

    part_path.replace(dest_path)
    return True, "", downloaded_in_file


def download_stt_model(
    models_root: Path,
    spec: STTModelSpec,
    include_fp32: bool,
    cancel_event: threading.Event,
    progress_callback: Callable[[int, int, float, str], None],
    base_url: str | None = None,
    verify_sha256: bool = DEFAULT_VERIFY_SHA256,
) -> tuple[bool, str]:
    """Скачивает файлы модели в models_root / spec.folder_name с докачкой и опциональной проверкой SHA-256."""
    model_dir = models_root / spec.folder_name
    model_dir.mkdir(parents=True, exist_ok=True)

    target_files = list(spec.meta_files) + [spec.int8_file]
    if include_fp32 and spec.fp32_file:
        target_files.append(spec.fp32_file)

    estimated_total = 235 * 1024 * 1024 + (920 * 1024 * 1024 if include_fp32 else 0)
    completed_bytes = 0
    start_time = time.monotonic()
    start_bytes = sum(
        (model_dir / f"{fn}.part").stat().st_size
        for fn in target_files
        if (model_dir / f"{fn}.part").is_file()
    )

    logger.info(
        f"STT DOWNLOAD: старт загрузки '{spec.folder_name}' (fp32={include_fp32}, sha256={verify_sha256})"
    )

    for filename in target_files:
        if cancel_event.is_set():
            return False, "Загрузка поставлена на паузу (можно продолжить позже)."

        dest_path = model_dir / filename
        url = spec.get_file_url(filename, override_base_url=base_url)
        expected_hash = spec.sha256.get(filename) if verify_sha256 else None

        def on_file_progress(total_done: int, total_est: int, fn: str = filename):
            elapsed = max(0.1, time.monotonic() - start_time)
            session_bytes = max(0, total_done - start_bytes)
            speed_mb_s = (session_bytes / (1024 * 1024)) / elapsed
            progress_callback(total_done, total_est, speed_mb_s, fn)

        ok, err_msg, file_size = _download_single_file_resumable(
            url=url,
            dest_path=dest_path,
            expected_sha256=expected_hash,
            cancel_event=cancel_event,
            on_bytes_progress=on_file_progress,
            base_downloaded=completed_bytes,
            estimated_total_all=estimated_total,
        )
        if not ok:
            logger.warning(f"STT DOWNLOAD прервана ({filename}): {err_msg}")
            return False, err_msg

        completed_bytes += file_size
        progress_callback(completed_bytes, max(estimated_total, completed_bytes), 0.0, filename)

    suffix = " и проверена по SHA-256!" if verify_sha256 else " и готова к работе!"
    logger.info(f"STT DOWNLOAD: модель '{spec.folder_name}' успешно загружена.")
    return True, f"Модель «{spec.folder_name}» скачана{suffix}"
