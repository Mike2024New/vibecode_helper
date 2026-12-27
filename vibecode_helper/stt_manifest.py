import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from loguru import logger

HF_BASE_URL = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
MANIFEST_FILENAME = "stt_models_manifest.json"
DEFAULT_VERIFY_SHA256 = True


@dataclass(frozen=True)
class STTModelSpec:
    folder_name: str
    repo_id: str
    title: str
    description: str
    meta_files: tuple[str, ...]
    int8_file: str
    fp32_file: str
    license_name: str = "MIT"
    authors: str = "SberDevices / ai-sage (GigaAM), Ilya Stupakov (ONNX)"
    source_url: str = ""
    base_resolve_url: str = ""
    sha256: dict[str, str] = field(default_factory=dict)

    def get_source_url(self) -> str:
        if self.source_url:
            return self.source_url
        return f"{HF_BASE_URL}/{self.repo_id}"

    def get_file_url(self, filename: str, override_base_url: str | None = None) -> str:
        if override_base_url:
            base = override_base_url.rstrip("/")
            return f"{base}/{self.repo_id}/resolve/main/{filename}?download=true"
        if self.base_resolve_url and "/resolve/" in self.base_resolve_url:
            return f"{self.base_resolve_url.rstrip('/')}/{filename}?download=true"
        return f"{HF_BASE_URL}/{self.repo_id}/resolve/main/{filename}?download=true"


BUILTIN_STT_MODELS: tuple[STTModelSpec, ...] = (
    STTModelSpec(
        folder_name="gigaam-v3-e2e-ctc",
        repo_id="istupakov/gigaam-v3-onnx",
        source_url=f"{HF_BASE_URL}/istupakov/gigaam-v3-onnx",
        base_resolve_url=f"{HF_BASE_URL}/istupakov/gigaam-v3-onnx/resolve/main",
        title="gigaam-v3-e2e-ctc",
        description="GigaAM v3 E2E — расставляет пунктуацию и числа прописью",
        license_name="MIT",
        authors="SberDevices / ai-sage (GigaAM), Ilya Stupakov (ONNX)",
        meta_files=("v3_e2e_ctc.yaml", "v3_e2e_ctc_vocab.txt"),
        int8_file="v3_e2e_ctc.int8.onnx",
        fp32_file="v3_e2e_ctc.onnx",
        sha256={
            "v3_e2e_ctc.int8.onnx": "2e3fcb7a7b66030336fd10c2fcfb033bd1dc7e1bf238fe5cfd83b1d0cfc9d28e",
            "v3_e2e_ctc.onnx": "377701bd33568f4733feec2db5b2dc12544fd09a5a5dfa69ccf55d161f84027a",
            "v3_e2e_ctc.yaml": "e67eca3a311ad7c8813d36dff6b8eeba7ad3459fd811d6faea2a26535754a358",
            "v3_e2e_ctc_vocab.txt": "142de7570b3de5b3035ce111a89c228e80e6085273731d944093ddf24fa539cd",
        },
    ),
    STTModelSpec(
        folder_name="gigaam-multilingual-ctc-onnx",
        repo_id="istupakov/gigaam-multilingual-ctc-onnx",
        source_url=f"{HF_BASE_URL}/istupakov/gigaam-multilingual-ctc-onnx",
        base_resolve_url=f"{HF_BASE_URL}/istupakov/gigaam-multilingual-ctc-onnx/resolve/main",
        title="gigaam-multilingual-ctc-onnx",
        description="Мультиязычная — отлично понимает англицизмы и термины",
        license_name="MIT",
        authors="SberDevices / ai-sage (GigaAM), Ilya Stupakov (ONNX)",
        meta_files=("config.json", "multilingual_ctc.yaml", "multilingual_vocab.txt"),
        int8_file="multilingual_ctc.int8.onnx",
        fp32_file="multilingual_ctc.onnx",
        sha256={
            "config.json": "dc078b91afa01d76669a0827c570e8865bd676bd357d97e8b8f4050592f06951",
            "multilingual_ctc.int8.onnx": "e08e27ae5669b39f0c378fae101bbbb9a80505f74f9b66719c309bf5b894a480",
            "multilingual_ctc.onnx": "8bc803289f9cb5147ee95451fd9bdba219b1ecf1ddcd59a3651177c103c9eeec",
            "multilingual_ctc.yaml": "b0235f72dc1ebee082162527d1576c6a6915647a22e5b0414d0c5bbc43c026ab",
            "multilingual_vocab.txt": "4d130287892e1099fedfb3f93c4b4cf8a263151158801680b28977d1be4133f4",
        },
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


def _serialize_manifest(
    specs: tuple[STTModelSpec, ...], verify_sha256: bool = DEFAULT_VERIFY_SHA256
) -> str:
    payload = {
        "verify_sha256": bool(verify_sha256),
        "models": [
            {
                "folder_name": s.folder_name,
                "repo_id": s.repo_id,
                "source_url": s.get_source_url(),
                "base_resolve_url": s.base_resolve_url
                if "/resolve/" in s.base_resolve_url
                else f"{HF_BASE_URL}/{s.repo_id}/resolve/main",
                "title": s.title,
                "description": s.description,
                "license": s.license_name,
                "authors": s.authors,
                "meta_files": list(s.meta_files),
                "int8_file": s.int8_file,
                "fp32_file": s.fp32_file,
                "sha256": dict(s.sha256),
            }
            for s in specs
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def load_stt_manifest_with_options(
    app_dir: Path | None,
) -> tuple[tuple[STTModelSpec, ...], bool]:
    """Загружает список моделей и флаг verify_sha256 из stt_models_manifest.json."""
    if app_dir is None:
        return BUILTIN_STT_MODELS, DEFAULT_VERIFY_SHA256

    manifest_path = app_dir / MANIFEST_FILENAME
    if not manifest_path.exists():
        try:
            manifest_path.write_text(
                _serialize_manifest(BUILTIN_STT_MODELS, DEFAULT_VERIFY_SHA256),
                encoding="utf-8",
            )
        except Exception as e:
            logger.warning(f"Не удалось создать {MANIFEST_FILENAME}: {e}")
        return BUILTIN_STT_MODELS, DEFAULT_VERIFY_SHA256

    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        verify_flag = bool(raw.get("verify_sha256", DEFAULT_VERIFY_SHA256))
        items = raw.get("models")
        if not isinstance(items, list) or not items:
            return BUILTIN_STT_MODELS, verify_flag

        parsed: list[STTModelSpec] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            folder = str(item.get("folder_name", "")).strip()
            repo = str(item.get("repo_id", "")).strip()
            int8_fn = str(item.get("int8_file", "")).strip()
            fp32_fn = str(item.get("fp32_file", "")).strip()
            if not (folder and repo and int8_fn):
                continue

            meta_raw = item.get("meta_files") or []
            meta_tuple = tuple(str(x).strip() for x in meta_raw if str(x).strip())
            sha_raw = item.get("sha256")
            sha_map = (
                {str(k).strip(): str(v).strip().lower() for k, v in sha_raw.items()}
                if isinstance(sha_raw, dict)
                else {}
            )

            parsed.append(
                STTModelSpec(
                    folder_name=folder,
                    repo_id=repo,
                    source_url=str(item.get("source_url", "")).strip(),
                    base_resolve_url=str(item.get("base_resolve_url", "")).strip(),
                    title=str(item.get("title") or folder).strip(),
                    description=str(item.get("description", "")).strip(),
                    license_name=str(item.get("license") or "MIT").strip(),
                    authors=str(
                        item.get("authors")
                        or "SberDevices / ai-sage (GigaAM), Ilya Stupakov (ONNX)"
                    ).strip(),
                    meta_files=meta_tuple,
                    int8_file=int8_fn,
                    fp32_file=fp32_fn,
                    sha256=sha_map,
                )
            )
        return (tuple(parsed) if parsed else BUILTIN_STT_MODELS), verify_flag
    except Exception as e:
        logger.warning(f"Ошибка чтения {MANIFEST_FILENAME}, используем встроенный список: {e}")
        return BUILTIN_STT_MODELS, DEFAULT_VERIFY_SHA256


def load_stt_models_manifest(app_dir: Path | None) -> tuple[STTModelSpec, ...]:
    specs, _ = load_stt_manifest_with_options(app_dir)
    return specs


def save_stt_manifest_verify_flag(app_dir: Path | None, verify_sha256: bool):
    """Обновляет флаг verify_sha256 в stt_models_manifest.json."""
    if app_dir is None:
        return
    manifest_path = app_dir / MANIFEST_FILENAME
    specs, _ = load_stt_manifest_with_options(app_dir)
    try:
        manifest_path.write_text(
            _serialize_manifest(specs, verify_sha256=verify_sha256),
            encoding="utf-8",
        )
    except Exception as e:
        logger.warning(f"Не удалось обновить verify_sha256 в {MANIFEST_FILENAME}: {e}")


def get_model_install_state(models_root: Path, spec: STTModelSpec) -> ModelInstallState:
    """Проверяет, какие веса модели уже скачаны, а какие остались в виде .part для докачки."""
    model_dir = models_root / spec.folder_name
    if not model_dir.exists() or not model_dir.is_dir():
        return ModelInstallState(spec, False, False, False, 0)

    has_int8 = (model_dir / spec.int8_file).is_file()
    has_fp32 = bool(spec.fp32_file) and (model_dir / spec.fp32_file).is_file()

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
