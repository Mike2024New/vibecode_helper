from pathlib import Path
from vibecode_helper.file_ops import (
    clean_relative_path,
    delete_file_and_cleanup,
    is_clipboard_just_path,
    looks_like_file_path,
    resolve_safe_target,
    write_code_to_file,
)


def test_clean_relative_path():
    assert clean_relative_path("  1. backend/app/main.py  ") == "backend/app/main.py"
    assert clean_relative_path("`frontend/package.json`") == "frontend/package.json"
    assert clean_relative_path('"/src/utils.py"') == "src/utils.py"
    assert clean_relative_path("12.   README.md") == "README.md"


def test_looks_like_file_path():
    # Валидные пути
    assert looks_like_file_path("backend/main.py") is True
    assert looks_like_file_path("Dockerfile") is True
    assert looks_like_file_path(".gitignore") is True
    assert looks_like_file_path("src/components/Button.tsx") is True

    # Не пути (код, команды, многострочный текст)
    assert looks_like_file_path("") is False
    assert looks_like_file_path("import os") is False
    assert looks_like_file_path("def main():") is False
    assert looks_like_file_path("x = 10; y = 20") is False
    assert looks_like_file_path("a" * 300 + ".py") is False


def test_is_clipboard_just_path():
    assert is_clipboard_just_path("backend/main.py", "backend/main.py") is True
    assert is_clipboard_just_path("1. `backend/main.py`", "backend/main.py") is True
    assert is_clipboard_just_path("print('hello')", "backend/main.py") is False
    assert is_clipboard_just_path("backend/main.py\nprint(1)", "backend/main.py") is False


def test_path_traversal_protection(tmp_path: Path):
    project_root = tmp_path / "my_project"
    project_root.mkdir()

    # Попытка выйти за пределы корня должна блокироваться
    assert resolve_safe_target(str(project_root), "../secret.txt") is None
    assert resolve_safe_target(str(project_root), "../../Windows/win.ini") is None

    # Нормальный путь внутри проекта разрешён
    safe = resolve_safe_target(str(project_root), "src/app.py")
    assert safe == (project_root / "src" / "app.py").resolve()


def test_write_and_delete_file_with_cleanup(tmp_path: Path):
    root = str(tmp_path)

    # 1. Создание нового файла со вложенными папками и кириллицей
    ok, msg, action, old_bytes = write_code_to_file(root, "a/b/c/hello.py", "print('Привет')\n")
    assert ok is True
    assert action == "CREATED"
    assert old_bytes is None

    created_file = tmp_path / "a" / "b" / "c" / "hello.py"
    assert created_file.exists()
    assert created_file.read_text(encoding="utf-8") == "print('Привет')\n"

    # 2. Обновление существующего файла
    ok2, _, action2, old_bytes2 = write_code_to_file(root, "a/b/c/hello.py", "print('Мир')\n")
    assert ok2 is True
    assert action2 == "UPDATED"
    assert old_bytes2 == "print('Привет')\n".encode("utf-8")

    # 3. Удаление файла и автоматическая зачистка пустых папок a/b/c
    ok_del, _, deleted_bytes = delete_file_and_cleanup(root, created_file, "a/b/c/hello.py")
    assert ok_del is True
    assert deleted_bytes == "print('Мир')\n".encode("utf-8")
    assert not created_file.exists()
    assert not (tmp_path / "a").exists()
