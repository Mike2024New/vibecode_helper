from pathlib import Path
from vibecode_helper import logger_setup


def test_ensure_gitignore_only_in_frozen_mode(tmp_path: Path, monkeypatch):
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text(".venv/\n__pycache__/\n", encoding="utf-8")

    # 1. В режиме разработки (.py) .gitignore не должен меняться
    monkeypatch.setattr(logger_setup, "is_frozen_exe", lambda: False)
    res_dev = logger_setup.ensure_gitignore(tmp_path, "VibeCodeHelper/")
    assert res_dev is None
    assert "VibeCodeHelper/" not in gitignore.read_text(encoding="utf-8")

    # 2. В режиме .exe папка должна добавиться один раз
    monkeypatch.setattr(logger_setup, "is_frozen_exe", lambda: True)
    res_exe = logger_setup.ensure_gitignore(tmp_path, "VibeCodeHelper/")
    assert res_exe is not None
    content = gitignore.read_text(encoding="utf-8")
    assert "VibeCodeHelper/" in content

    # 3. Повторный вызов не создаёт дубликат
    res_second = logger_setup.ensure_gitignore(tmp_path, "VibeCodeHelper/")
    assert res_second is None
    assert content.count("VibeCodeHelper/") == 1
