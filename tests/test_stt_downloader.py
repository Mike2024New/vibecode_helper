import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from vibecode_helper.stt_downloader import (
    BUILTIN_STT_MODELS,
    STTModelSpec,
    download_stt_model,
    get_model_install_state,
)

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

def test_resumable_http_range_download(tmp_path: Path):
    """Проверяет скачивание с поддержкой HTTP Range-докачки после обрыва связи."""
    payloads = {
        "/test/repo/resolve/main/vocab.txt": b"a 0\nb 1\n",
        "/test/repo/resolve/main/model.int8.onnx": b"ONNX_HEADER_" + (b"X" * 100_000),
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
        spec = STTModelSpec(
            folder_name="demo-stt",
            repo_id="test/repo",
            title="demo-stt",
            description="Test model",
            meta_files=("vocab.txt",),
            int8_file="model.int8.onnx",
            fp32_file="model.onnx",
        )

        model_dir = tmp_path / "demo-stt"
        model_dir.mkdir()
        (model_dir / "model.int8.onnx.part").write_bytes(b"ONNX_HEADER_")

        cancel_event = threading.Event()
        progress_calls: list[tuple[int, int]] = []

        ok, msg = download_stt_model(
            models_root=tmp_path,
            spec=spec,
            include_fp32=False,
            cancel_event=cancel_event,
            progress_callback=lambda done, total, _spd, _fn: progress_calls.append((done, total)),
            base_url=f"http://127.0.0.1:{port}",
        )

        assert ok is True
        assert "успешно скачана" in msg
        assert (model_dir / "vocab.txt").read_bytes() == payloads["/test/repo/resolve/main/vocab.txt"]
        assert (model_dir / "model.int8.onnx").read_bytes() == payloads["/test/repo/resolve/main/model.int8.onnx"]
        assert not (model_dir / "model.int8.onnx.part").exists()
        assert len(progress_calls) > 0
    finally:
        server.shutdown()
        server.server_close()
