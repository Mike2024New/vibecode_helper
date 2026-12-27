import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from loguru import logger

HF_BASE_URL = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")

@dataclass(frozen=True)
class STTModelSpec:
    folder_name: str
    repo_id: str
    title: str
    description: str
    meta_files: tuple[str, ...]
    int8_file: str
    fp32_file: str

BUILTIN_STT_MODELS: tuple[STTModelSpec, ...] = (
    STTModelSpec(
        folder_name="gigaam-v3-e2e-ctc",
        repo_id="istupakov/gigaam-v3-onnx",
        title="gigaam-v3-e2e-ctc",
        description="GigaAM v3 E2E — расставляет пунктуацию и числа прописью",
        meta_files=("v3_e2e_ctc.yaml", "v3_e2e_ctc_vocab.txt"),
        int8_file="v3_e2e_ctc.int8.onnx",
        fp32_file="v3_e2e_ctc.onnx",
    ),
    STTModelSpec(
        folder_name="gigaam-multilingual-ctc-onnx",
        repo_id="istupakov/gigaam-multilingual-ctc-onnx",
        title="gigaam-multilingual-ctc-onnx",
        description="Мультиязычная — отлично понимает англицизмы и термины",
        meta_files=("config.json", "multilingual_ctc.yaml", "multilingual_vocab.txt"),
        int8_file="multilingual_ctc.int8.onnx",
        fp32_file="multilingual_ctc.onnx",
    ),
)

@dataclass
class ModelInstallState:
    spec: STTModelSpec
    has_int8: bool
    has_fp32: bool
    has_partial: bool
    partial_bytes: int

    @property
    def is_installed(self) -> bool:
        return self.has_int8 or self.has_fp32

def get_model_install_state(models_root: Path, spec: STTModelSpec) -> ModelInstallState:
    """Проверяет, какие веса модели уже скачаны, а какие остались в виде .part для докачки."""
    model_dir = models_root / spec.folder_name
    if not model_dir.exists() or not model_dir.is_dir():
        return ModelInstallState(spec, False, False, False, 0)

    has_int8 = (model_dir / spec.int8_file).is_file()
    has_fp32 = (model_dir / spec.fp32_file).is_file()

    partial_bytes = 0
    has_partial = False
    for part_file in model_dir.glob("*.part"):
        if part_file.is_file():
            has_partial = True
            try:
                partial_bytes += part_file.stat().st_size
            except OSError:
                pass

    return ModelInstallState(
        spec=spec,
        has_int8=has_int8,
        has_fp32=has_fp32,
        has_partial=has_partial,
        partial_bytes=partial_bytes,
    )

def build_hf_resolve_url(repo_id: str, filename: str, base_url: str = HF_BASE_URL) -> str:
    return f"{base_url.rstrip('/')}/{repo_id}/resolve/main/{filename}?download=true"

def _download_single_file_resumable(
    url: str,
    dest_path: Path,
    cancel_event: threading.Event,
    on_bytes_progress: Callable[[int, int], None],
    base_downloaded: int,
    estimated_total_all: int,
    timeout: float = 20.0,
) -> tuple[bool, str, int]:
    """
    Скачивает один файл во временный .part с поддержкой HTTP Range-докачки.
    Возвращает: (успех, сообщение_об_ошибке, итоговый_размер_файла_в_байтах).
    """
    if dest_path.is_file() and dest_path.stat().st_size > 0:
        size = dest_path.stat().st_size
        return True, "", size

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_name(dest_path.name + ".part")
    existing_offset = part_path.stat().st_size if part_path.is_file() else 0

    headers = {
        "User-Agent": "VibeCodeHelper/1.5 (https://github.com)",
    }
    hf_token = (
        os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN") or ""
    ).strip()
    if hf_token:
        headers["Authorization"] = f"Bearer {hf_token}"

    if existing_offset > 0:
        headers["Range"] = f"bytes={existing_offset}-"

    req = urllib.request.Request(url, headers=headers)
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code == 416 and part_path.is_file() and part_path.stat().st_size > 0:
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

    part_path.replace(dest_path)
    return True, "", downloaded_in_file

def download_stt_model(
    models_root: Path,
    spec: STTModelSpec,
    include_fp32: bool,
    cancel_event: threading.Event,
    progress_callback: Callable[[int, int, float, str], None],
    base_url: str = HF_BASE_URL,
) -> tuple[bool, str]:
    """
    Скачивает необходимые файлы модели в models_root / spec.folder_name с поддержкой докачки.
    progress_callback(downloaded_bytes, total_bytes, speed_mb_s, current_filename).
    """
    model_dir = models_root / spec.folder_name
    model_dir.mkdir(parents=True, exist_ok=True)

    target_files = list(spec.meta_files) + [spec.int8_file]
    if include_fp32:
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
        f"STT DOWNLOAD: старт загрузки '{spec.folder_name}' (fp32={include_fp32}) из {base_url}"
    )

    for filename in target_files:
        if cancel_event.is_set():
            return False, "Загрузка поставлена на паузу (можно продолжить позже)."

        dest_path = model_dir / filename
        url = build_hf_resolve_url(spec.repo_id, filename, base_url=base_url)

        def on_file_progress(total_done: int, total_est: int, fn: str = filename):
            elapsed = max(0.1, time.monotonic() - start_time)
            session_bytes = max(0, total_done - start_bytes)
            speed_mb_s = (session_bytes / (1024 * 1024)) / elapsed
            progress_callback(total_done, total_est, speed_mb_s, fn)

        ok, err_msg, file_size = _download_single_file_resumable(
            url=url,
            dest_path=dest_path,
            cancel_event=cancel_event,
            on_bytes_progress=on_file_progress,
            base_downloaded=completed_bytes,
            estimated_total_all=estimated_total,
        )
        if not ok:
            logger.warning(f"STT DOWNLOAD прервана ({filename}): {err_msg}")
            return False, err_msg

        completed_bytes += file_size
        progress_callback(
            completed_bytes,
            max(estimated_total, completed_bytes),
            0.0,
            filename,
        )

    logger.info(f"STT DOWNLOAD: модель '{spec.folder_name}' успешно загружена.")
    return True, f"Модель «{spec.folder_name}» успешно скачана и готова к работе!"
