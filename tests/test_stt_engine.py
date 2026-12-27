from pathlib import Path
import numpy as np

from vibecode_helper.stt_engine import (
    LocalSTTEngine,
    SAMPLE_RATE,
    discover_local_stt_models,
    infer_onnx_asr_model_id,
)


def test_infer_onnx_asr_model_id():
    assert infer_onnx_asr_model_id("gigaam-multilingual-ctc-onnx") == "gigaam-multilingual-ctc"
    assert infer_onnx_asr_model_id("gigaam-v3-e2e-ctc") == "gigaam-v3-e2e-ctc"
    assert infer_onnx_asr_model_id("custom-model-onnx") == "custom-model"


def test_discover_local_stt_models(tmp_path: Path):
    # 1. Пустая или несуществующая папка models
    assert discover_local_stt_models(tmp_path / "missing") == []

    models_dir = tmp_path / "models"
    models_dir.mkdir()

    # Папка без .onnx файлов должна игнорироваться
    (models_dir / "empty_folder").mkdir()
    (models_dir / "empty_folder" / "README.md").write_text("info", encoding="utf-8")

    # Модель 1: multilingual с int8 и fp32
    m1 = models_dir / "gigaam-multilingual-ctc-onnx"
    m1.mkdir()
    (m1 / "multilingual_ctc.int8.onnx").write_bytes(b"fake_int8")
    (m1 / "multilingual_ctc.onnx").write_bytes(b"fake_fp32")
    (m1 / "multilingual_vocab.txt").write_text("a 0\n", encoding="utf-8")

    # Модель 2: v3-e2e только с fp32
    m2 = models_dir / "gigaam-v3-e2e-ctc"
    m2.mkdir()
    (m2 / "v3_e2e_ctc.onnx").write_bytes(b"fake_fp32")

    found = discover_local_stt_models(models_dir)
    assert len(found) == 2

    assert found[0].folder_name == "gigaam-multilingual-ctc-onnx"
    assert found[0].model_id == "gigaam-multilingual-ctc"
    assert found[0].has_int8 is True
    assert found[0].has_fp32 is True

    assert found[1].folder_name == "gigaam-v3-e2e-ctc"
    assert found[1].model_id == "gigaam-v3-e2e-ctc"
    assert found[1].has_int8 is False
    assert found[1].has_fp32 is True


def test_stt_engine_short_audio_and_mock_transcribe(tmp_path: Path, monkeypatch):
    models_dir = tmp_path / "models"
    m1 = models_dir / "gigaam-v3-e2e-ctc"
    m1.mkdir(parents=True)
    (m1 / "v3_e2e_ctc.int8.onnx").write_bytes(b"fake")

    engine = LocalSTTEngine(models_dir)

    # Слишком короткая запись отклоняется
    tiny_audio = np.zeros(int(SAMPLE_RATE * 0.05), dtype=np.float32)
    ok_short, msg_short = engine.transcribe_audio(tiny_audio, "gigaam-v3-e2e-ctc")
    assert ok_short is False
    assert "короткая" in msg_short.lower()

    # Подменяем загрузку ONNX-модели на фейковую для проверки цикла распознавания
    class _DummyModel:
        def recognize(self, audio, sample_rate=16000):
            assert sample_rate == SAMPLE_RATE
            return "Привет, это тестовая диктовка!"

    monkeypatch.setattr(engine, "_get_or_load_model", lambda *_a, **_kw: _DummyModel())

    valid_audio = np.ones(SAMPLE_RATE, dtype=np.float32) * 0.01
    ok, text = engine.transcribe_audio(valid_audio, "gigaam-v3-e2e-ctc", prefer_int8=True)
    assert ok is True
    assert text == "Привет, это тестовая диктовка!"
