import json
from pathlib import Path
from tkinter import TclError
import pytest

from vibecode_helper.ui import app as app_module
from vibecode_helper.ui.app import CodePasterApp


def test_app_smoke_startup_tabs_and_compact_mode(tmp_path: Path, monkeypatch):
    """Smoke-тест: запуск GUI, вкладки, компактный режим и сохранение полной геометрии."""
    fake_entry = tmp_path / "main.py"
    monkeypatch.setattr(app_module, "get_app_executable_path", lambda: fake_entry)

    try:
        application = CodePasterApp()
    except TclError as exc:
        pytest.skip(f"Графический дисплей недоступен в текущем окружении: {exc}")

    try:
        application.update()

        # 1. Проверяем все 5 вкладок
        expected_tabs = ["Главная", "📦 Контекст", "💬 Промпты", "📊 Токены", "⚙ Настройки"]
        for tab_name in expected_tabs:
            application.tabview.set(tab_name)
            application.update()

        # 2. Переходим в компактный мини-режим и обратно
        application.tabview.set("Главная")
        application.toggle_compact_mode()
        application.update()
        assert application.is_compact_mode is True

        application.toggle_compact_mode()
        application.update()
        assert application.is_compact_mode is False

        # 3. Переключаем подмешивание промптов в контекст
        application.include_prompts_var.set(True)
        application.on_toggle_include_prompts()
        assert application.include_prompts_in_context is True

        # 4. Снова включаем мини-режим перед закрытием, чтобы проверить защиту геометрии
        application.toggle_compact_mode()
        application.update()

        assert len(application.presets) >= 1
        assert any(p.get("is_system") for p in application.prompts)
    finally:
        application.on_closing()

    presets_file = tmp_path / "presets.json"
    assert presets_file.exists()
    saved_data = json.loads(presets_file.read_text(encoding="utf-8"))
    assert saved_data["include_prompts_in_context"] is True
    # При закрытии из компактного режима не должна сохраняться ширина 340px
    assert not str(saved_data.get("window_geometry", "")).startswith("340x110")
