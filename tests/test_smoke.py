from pathlib import Path
from tkinter import TclError
import pytest

from vibecode_helper.ui import app as app_module
from vibecode_helper.ui.app import CodePasterApp


def test_app_smoke_startup_and_tabs(tmp_path: Path, monkeypatch):
    """Smoke-тест: проверка запуска GUI, инициализации всех вкладок и корректного закрытия."""
    fake_entry = tmp_path / "main.py"
    monkeypatch.setattr(app_module, "get_app_executable_path", lambda: fake_entry)

    try:
        application = CodePasterApp()
    except TclError as exc:
        pytest.skip(f"Графический дисплей недоступен в текущем окружении: {exc}")

    try:
        application.update()

        # Проверяем, что все 5 вкладок созданы
        expected_tabs = ["Главная", "📦 Контекст", "💬 Промпты", "📊 Токены", "⚙ Настройки"]
        for tab_name in expected_tabs:
            application.tabview.set(tab_name)
            application.update()

        # Проверяем, что системный промпт и пресеты загрузились
        assert len(application.presets) >= 1
        assert any(p.get("is_system") for p in application.prompts)
        assert (tmp_path / "presets.json").exists()
    finally:
        application.on_closing()
