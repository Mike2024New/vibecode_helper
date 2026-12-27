import json
from pathlib import Path
from tkinter import TclError
import pytest

from vibecode_helper.ui import app as app_module
from vibecode_helper.ui.app import CodePasterApp


def test_app_smoke_startup_tabs_and_compact_mode(tmp_path: Path, monkeypatch):
    """Smoke-тест: GUI, вкладки, компактный режим, авто-ловушка, группы контекста и сохранение."""
    fake_entry = tmp_path / "main.py"
    (tmp_path / "sample.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "app.log").write_text("INFO ok\n", encoding="utf-8")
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

        # 3. Проверяем работу авто-ловушки буфера с маркером
        application.clipboard_clear()
        application.clipboard_append("старый текст без маркера")
        application.update()

        application.toggle_auto_watch()
        assert application.is_auto_watch is True

        application.clipboard_clear()
        application.clipboard_append("# ~VibeCodeHelper.file:auto_created.py~\nprint(42)\n")
        application.update()
        application._poll_clipboard_for_marker()
        application.update()

        created_file = tmp_path / "auto_created.py"
        assert created_file.exists()
        assert created_file.read_text(encoding="utf-8") == "print(42)\n"

        application.toggle_auto_watch()
        assert application.is_auto_watch is False

        application.toggle_compact_mode()
        application.update()
        assert application.is_compact_mode is False

        # 4. Проверяем групповой выбор плашек на вкладке Контекст
        application.tabview.set("📦 Контекст")
        application.update()
        assert len(application.presets) >= 2

        application.toggle_preset_selected(0, True)
        application.toggle_preset_selected(1, True)
        application.update()

        assert application.group_copy_text_btn.cget("text") == "📋 Текст (2)"
        assert application.group_copy_file_btn.cget("text") == "📄 Файл (2)"

        application.copy_selected_group(as_file=False)
        application.update()
        copied_group = application.clipboard_get()
        assert "ГРУППА ШАБЛОНОВ (2):" in copied_group
        assert "sample.py" in copied_group
        assert "app.log" in copied_group

        # 5. Переключаем подмешивание промптов в контекст
        application.include_prompts_var.set(True)
        application.on_toggle_include_prompts()
        assert application.include_prompts_in_context is True

        # 6. Снова включаем мини-режим перед закрытием, чтобы проверить защиту геометрии
        application.toggle_compact_mode()
        application.update()

        assert any(p.get("is_system") for p in application.prompts)
    finally:
        application.on_closing()

    presets_file = tmp_path / "presets.json"
    assert presets_file.exists()
    saved_data = json.loads(presets_file.read_text(encoding="utf-8"))
    assert saved_data["include_prompts_in_context"] is True
    assert saved_data["presets"][0]["selected"] is True
    assert saved_data["presets"][1]["selected"] is True
    assert not str(saved_data.get("window_geometry", "")).startswith("340x110")
