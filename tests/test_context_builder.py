from pathlib import Path
from vibecode_helper.context_builder import estimate_tokens_smart, generate_context_payload
from vibecode_helper.ui.context_actions import build_context_with_optional_prompts


def setup_sample_project(root: Path):
    (root / "backend").mkdir()
    (root / "backend" / "main.py").write_text("from fastapi import FastAPI\n", encoding="utf-8")
    (root / "backend" / "app.log").write_text("INFO: started\n", encoding="utf-8")

    (root / "frontend").mkdir()
    (root / "frontend" / "index.tsx").write_text("export const App = () => null;\n", encoding="utf-8")

    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("[core]\n", encoding="utf-8")

    (root / "copies").mkdir()
    (root / "copies" / "temp_context.txt").write_text("дубликат контекста\n", encoding="utf-8")

    (root / "logs").mkdir()
    (root / "logs" / "vibecode.log").write_text("2026-01-01 INFO\n", encoding="utf-8")

    (root / "CONTEXT_MAIN.md").write_text("# Архитектура\n", encoding="utf-8")
    (root / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00")


def test_context_exclude_mode_and_tree(tmp_path: Path):
    setup_sample_project(tmp_path)

    preset = {
        "name": "Весь проект",
        "start_path": ".",
        "patterns": "*.log",
        "include_only": False,
    }
    ok, payload, stats = generate_context_payload(
        project_root=str(tmp_path),
        preset=preset,
        global_excludes=[".git", "*.png"],
    )

    assert ok is True
    assert stats["files"] == 3  # main.py, index.tsx, CONTEXT_MAIN.md
    assert stats["code_lines"] == 3
    assert stats["lines"] == len(payload.splitlines())
    assert stats["tokens"] > 0
    assert "📁 .git [содержимое скрыто]" in payload
    assert "📁 copies [содержимое скрыто]" in payload
    assert "📁 logs" in payload
    assert "ФАЙЛ: backend/main.py" in payload
    assert "ФАЙЛ: frontend/index.tsx" in payload
    assert "app.log" not in payload
    assert "vibecode.log" not in payload
    assert "logo.png" not in payload
    assert "temp_context.txt" not in payload


def test_context_logs_preset_sees_logs_dir(tmp_path: Path):
    setup_sample_project(tmp_path)

    preset = {
        "name": "Логи (.log)",
        "start_path": ".",
        "patterns": "*.log",
        "include_only": True,
    }
    ok, payload, stats = generate_context_payload(
        project_root=str(tmp_path),
        preset=preset,
        global_excludes=[".git", "*.png"],
    )

    assert ok is True
    assert stats["files"] == 2  # backend/app.log и logs/vibecode.log
    assert "ФАЙЛ: logs/vibecode.log" in payload
    assert "ФАЙЛ: backend/app.log" in payload


def test_context_include_only_inversion_mode(tmp_path: Path):
    setup_sample_project(tmp_path)

    preset = {
        "name": "Только CONTEXT*",
        "start_path": ".",
        "patterns": "*CONTEXT*",
        "include_only": True,
    }
    ok, payload, stats = generate_context_payload(
        project_root=str(tmp_path),
        preset=preset,
        global_excludes=[".git"],
    )

    assert ok is True
    assert stats["files"] == 1
    assert "ФАЙЛ: CONTEXT_MAIN.md" in payload
    assert "backend/main.py" not in payload


def test_estimate_tokens_smart():
    assert estimate_tokens_smart("") == (0, 0, 0)

    code_text = "def calculate_sum(a: int, b: int) -> int:\n    return a + b\n"
    tok_code, cyr_code, other_code = estimate_tokens_smart(code_text)
    assert cyr_code == 0
    assert other_code == len(code_text)
    assert tok_code == int(round(len(code_text) / 3.8))

    ru_text = "Привет мир, это тестовая строка на русском языке для проверки!"
    tok_ru, cyr_ru, _ = estimate_tokens_smart(ru_text)
    assert cyr_ru > 0
    assert tok_ru > tok_code


def test_build_context_with_optional_prompts(tmp_path: Path):
    setup_sample_project(tmp_path)
    preset = {"name": "Весь проект", "start_path": ".", "patterns": "*.log", "include_only": False}
    prompts = [
        {"name": "Маркер", "text": "Добавляй маркер пути", "enabled": True},
        {"name": "Выключенный", "text": "Не добавлять", "enabled": False},
    ]

    # 1. Свитч выключен -> промпты не добавляются
    ok_off, payload_off, stats_off = build_context_with_optional_prompts(
        project_root=str(tmp_path),
        preset=preset,
        global_excludes=[".git", "*.png"],
        extra_ignore_dir=None,
        include_prompts=False,
        prompts=prompts,
    )
    assert ok_off is True
    assert "VibeCodeHelper (prompts):" not in payload_off
    assert "prompts_count" not in stats_off

    # 2. Свитч включён -> активные промпты подшиты в конец, статистика пересчитана
    ok_on, payload_on, stats_on = build_context_with_optional_prompts(
        project_root=str(tmp_path),
        preset=preset,
        global_excludes=[".git", "*.png"],
        extra_ignore_dir=None,
        include_prompts=True,
        prompts=prompts,
    )
    assert ok_on is True
    assert "VibeCodeHelper (prompts):" in payload_on
    assert "1. [Маркер]: Добавляй маркер пути" in payload_on
    assert "Выключенный" not in payload_on
    assert stats_on["prompts_count"] == 1
    assert stats_on["tokens"] > stats_off["tokens"]
