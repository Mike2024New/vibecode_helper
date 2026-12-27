import threading
from dataclasses import dataclass
from pathlib import Path
from loguru import logger

SAMPLE_RATE = 16_000

MODEL_HINTS: dict[str, tuple[str, str]] = {
    "gigaam-multilingual-ctc-onnx": (
        "gigaam-multilingual-ctc",
        "Мультиязычная (отлично понимает англицизмы и термины)",
    ),
    "gigaam-v3-e2e-ctc": (
        "gigaam-v3-e2e-ctc",
        "GigaAM v3 E2E (расставляет пунктуацию и числа прописью)",
    ),
}

@dataclass
class LocalSTTModelInfo:
    folder_name: str
    model_id: str
    model_dir: Path
    description: str
    has_int8: bool
    has_fp32: bool

def infer_onnx_asr_model_id(folder_name: str) -> str:
    """Сопоставляет имя локальной папки модели с идентификатором onnx-asr."""
    lower = folder_name.lower().strip()
    if folder_name in MODEL_HINTS:
        return MODEL_HINTS[folder_name][0]
    if lower.endswith("-onnx"):
        lower = lower[:-5]
    if "multilingual" in lower:
        return "gigaam-multilingual-ctc"
    return lower

def discover_local_stt_models(models_root: Path) -> list[LocalSTTModelInfo]:
    """Сканирует папку models/ и возвращает список готовых (полностью скачанных) ONNX-моделей."""
    if not models_root.exists() or not models_root.is_dir():
        return []

    discovered: list[LocalSTTModelInfo] = []
    for entry in sorted(models_root.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir():
            continue

        # Учитываем только завершённые .onnx файлы (игнорируя временные .onnx.part)
        onnx_files = [f for f in entry.glob("*.onnx") if f.is_file()]
        if not onnx_files:
            continue

        has_int8 = any("int8" in f.name.lower() for f in onnx_files)
        has_fp32 = any("int8" not in f.name.lower() for f in onnx_files)

        hint = MODEL_HINTS.get(entry.name)
        model_id = hint[0] if hint else infer_onnx_asr_model_id(entry.name)
        desc = hint[1] if hint else f"Локальная ONNX-модель ({entry.name})"

        discovered.append(
            LocalSTTModelInfo(
                folder_name=entry.name,
                model_id=model_id,
                model_dir=entry.resolve(),
                description=desc,
                has_int8=has_int8,
                has_fp32=has_fp32,
            )
        )

    return discovered

class LocalSTTEngine:
    """Движок записи с микрофона и локального распознавания речи через onnx-asr."""

    def __init__(self, models_root: Path):
        self.models_root = models_root
        self._lock = threading.Lock()
        self._stream = None
        self._chunks: list = []
        self._is_recording = False
        self._loaded_key: tuple[str, str | None] | None = None
        self._loaded_model = None

    @property
    def is_recording(self) -> bool:
        return self._is_recording

    def list_models(self) -> list[LocalSTTModelInfo]:
        return discover_local_stt_models(self.models_root)

    def reset_cached_model(self):
        """Сбрасывает закэшированную модель (например, после докачки новых весов)."""
        self._loaded_model = None
        self._loaded_key = None

    def start_recording(self) -> tuple[bool, str]:
        """Запускает захват аудио с микрофона (16 kHz, mono)."""
        with self._lock:
            if self._is_recording:
                return False, "Запись уже запущена."

            try:
                import sounddevice as sd
            except Exception as e:
                logger.error(f"Библиотека sounddevice недоступна: {e}")
                return False, "Не установлен пакет sounddevice (выполните uv sync)."

            self._chunks = []

            def audio_callback(indata, _frames, _time_info, status):
                if status:
                    logger.debug(f"STT audio status: {status}")
                if self._is_recording:
                    self._chunks.append(indata.copy())

            try:
                self._stream = sd.InputStream(
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                    callback=audio_callback,
                )
                self._stream.start()
                self._is_recording = True
                logger.info("STT: начата запись с микрофона.")
                return True, "🎙 Идёт запись... Нажмите кнопку ещё раз для вставки"
            except Exception as e:
                self._stream = None
                self._is_recording = False
                logger.exception(f"Ошибка запуска микрофона: {e}")
                return False, f"Ошибка микрофона: {e}"

    def stop_recording_and_get_audio(self):
        """Останавливает запись и склеивает записанные чанки в одномерный float32 массив."""
        with self._lock:
            self._is_recording = False
            stream = self._stream
            self._stream = None
            chunks = self._chunks
            self._chunks = []

        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception as e:
                logger.warning(f"Ошибка при закрытии аудиопотока: {e}")

        if not chunks:
            return None

        import numpy as np

        audio = np.concatenate(chunks, axis=0).reshape(-1).astype(np.float32)
        return audio if audio.size > 0 else None

    def _get_or_load_model(
        self, model_info: LocalSTTModelInfo, prefer_int8: bool = True
    ):
        quant: str | None = None
        if prefer_int8 and model_info.has_int8:
            quant = "int8"
        elif not model_info.has_fp32 and model_info.has_int8:
            quant = "int8"

        cache_key = (str(model_info.model_dir), quant)
        if self._loaded_model is not None and self._loaded_key == cache_key:
            return self._loaded_model

        import onnx_asr

        logger.info(
            f"STT: загрузка модели '{model_info.folder_name}' (id={model_info.model_id}, quant={quant})..."
        )
        if quant:
            model = onnx_asr.load_model(
                model_info.model_id,
                str(model_info.model_dir),
                quantization=quant,
            )
        else:
            model = onnx_asr.load_model(
                model_info.model_id,
                str(model_info.model_dir),
            )

        self._loaded_model = model
        self._loaded_key = cache_key
        return model

    def transcribe_audio(
        self,
        audio,
        folder_name: str,
        prefer_int8: bool = True,
    ) -> tuple[bool, str]:
        """Распознаёт записанный аудиомассив выбранной локальной моделью."""
        if audio is None or getattr(audio, "size", 0) < int(SAMPLE_RATE * 0.15):
            return False, "Слишком короткая запись (скажите фразу чуть длиннее)."

        models = self.list_models()
        if not models:
            return False, f"В папке {self.models_root} не найдено ни одной ONNX-модели."

        selected = next((m for m in models if m.folder_name == folder_name), models[0])

        try:
            model = self._get_or_load_model(selected, prefer_int8=prefer_int8)
            raw_res = model.recognize(audio, sample_rate=SAMPLE_RATE)
            text = raw_res.strip() if isinstance(raw_res, str) else " ".join(raw_res).strip()
            if not text:
                return False, "Речь не распознана (тишина или неразборчиво)."
            logger.info(
                f"STT: распознано {len(text)} симв. моделью {selected.folder_name}"
            )
            return True, text
        except Exception as e:
            logger.exception(f"Ошибка распознавания речи ({selected.folder_name}): {e}")
            return False, f"Ошибка STT: {e}"
