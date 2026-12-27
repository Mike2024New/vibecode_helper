import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from vibecode_helper.stt_downloader import (
    BUILTIN_STT_MODELS,
    MANIFEST_FILENAME,
    STTModelSpec,
    download_stt_model,
    get_model_install_state,
    load_stt_models_manifest,
)


def test_manifest_creation_and_custom_override(tmp_path: Path):
    # 1. Если манифеста ещё нет — он автоматически создаётся из встроенного эталона
    specs = load_stt_models_manifest(tmp_path)
    assert len(specs) == 2
    manifest_file = tmp_path / MANIFEST_FILENAME
    assert manifest_file.exists()

    # 2. Если пользователь вручную поправил URL или хеш в stt_models_manifest.json — подхватывается
    raw = json.loads(manifest_file.read_text(encoding="utf-8"))
    custom_url = "https://hf-mirror.com"
    raw["models"][0]["source_url"] = custom_url
    manifest_file.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    reloaded = load_stt_models_manifest(tmp_path)
    assert reloaded[0].get_source_url() == custom_url


def test_get_model_install_state(tmp_path: Path):
    spec = BUILTIN_STT_MODELS[0]
    assert spec.repo_id == "istupakov/gigaam-v3-onnx"

    state_empty = get_model_install_state(tmp_path, spec)
    assert state_empty.is_installed is False
    assert state_empty.has_partial is False

    model_dir = tmp_path / spec.folder_name
    model_dir.mkdir()
    part_file = model_dir / f"{spec.int8_file}.part"
    part_file.write_bytes(b"0" * 4096)

    state_part = get_model_install_state(tmp_path, spec)
    assert state_part.is_installed is False
    assert state_part.has_partial is True
    assert state_part.partial_bytes == 4096

    part_file.replace(model_dir / spec.int8_file)
    state_int8 = get_model_install_state(tmp_path, spec)
    assert state_int8.is_installed is True
    assert state_int8.has_int8 is True
    assert state_int8.has_fp32 is False
    assert state_int8.has_partial is False


def test_resumable_download_with_sha256_verification(tmp_path: Path):
    """Проверяет HTTP Range-докачку и обязательную проверку SHA-256 (включая отклонённую подмену)."""
    vocab_bytes = b"a 0\nb 1\n"
    onnx_bytes = b"ONNX_HEADER_" + (b"X" * 100_000)

    vocab_sha = hashlib.sha256(vocab_bytes).hexdigest()
    onnx_sha = hashlib.sha256(onnx_bytes).hexdigest()

    payloads = {
        "/test/repo/resolve/main/vocab.txt": vocab_bytes,
        "/test/repo/resolve/main/model.int8.onnx": onnx_bytes,
    }

    class RangeHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            clean_path = urlparse(self.path).path
            data = payloads.get(clean_path)
            if data is None:
                self.send_response(404)
                self.end_headers()
                return

            range_hdr = self.headers.get("Range")
            if range_hdr and range_hdr.startswith("bytes="):
                start = int(range_hdr.replace("bytes=", "").split("-")[0])
                sliced = data[start:]
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}")
                self.send_header("Content-Length", str(len(sliced)))
                self.end_headers()
                self.wfile.write(sliced)
            else:
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), RangeHandler)
    port = server.server_address[1]
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    try:
        # 1. Проверяем отклонение файла при несовпадении SHA-256 (когда verify_sha256=True)
        tampered_spec = STTModelSpec(
            folder_name="tampered-stt",
            repo_id="test/repo",
            title="tampered-stt",
            description="Tampered test",
            meta_files=("vocab.txt",),
            int8_file="model.int8.onnx",
            fp32_file="model.onnx",
            sha256={"vocab.txt": "0" * 64, "model.int8.onnx": onnx_sha},
        )
        ok_bad, msg_bad = download_stt_model(
            models_root=tmp_path,
            spec=tampered_spec,
            include_fp32=False,
            cancel_event=threading.Event(),
            progress_callback=lambda *_a: None,
            base_url=f"http://127.0.0.1:{port}",
            verify_sha256=True,
        )
        assert ok_bad is False
        assert "SHA-256" in msg_bad
        assert not (tmp_path / "tampered-stt" / "vocab.txt").exists()

        # 2. Проверяем успешную докачку и прохождение SHA-256
        valid_spec = STTModelSpec(
            folder_name="demo-stt",
            repo_id="test/repo",
            title="demo-stt",
            description="Valid test",
            meta_files=("vocab.txt",),
            int8_file="model.int8.onnx",
            fp32_file="model.onnx",
            sha256={"vocab.txt": vocab_sha, "model.int8.onnx": onnx_sha},
        )

        model_dir = tmp_path / "demo-stt"
        model_dir.mkdir()
        (model_dir / "model.int8.onnx.part").write_bytes(b"ONNX_HEADER_")

        ok_good, msg_good = download_stt_model(
            models_root=tmp_path,
            spec=valid_spec,
            include_fp32=False,
            cancel_event=threading.Event(),
            progress_callback=lambda *_a: None,
            base_url=f"http://127.0.0.1:{port}",
            verify_sha256=True,
        )
        assert ok_good is True
        assert "SHA-256" in msg_good
        assert (model_dir / "model.int8.onnx").read_bytes() == onnx_bytes
        assert not (model_dir / "model.int8.onnx.part").exists()
    finally:
        server.shutdown()
        server.server_close()
