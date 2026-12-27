# <VibeCodeHelper.start>
# <VibeCodeHelper.file:tests/test_file_ops.py>
from pathlib import Path
from vibecode_helper.file_ops import (
    clean_relative_path,
    delete_file_and_cleanup,
    extract_all_tagged_blocks,
    extract_path_from_code_marker,
    extract_tagged_blocks_checked,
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
    assert looks_like_file_path("backend/main.py") is True
    assert looks_like_file_path("Dockerfile") is True
    assert looks_like_file_path(".gitignore") is True
    assert looks_like_file_path("src/components/Button.tsx") is True

    assert looks_like_file_path("") is False
    assert looks_like_file_path("import os") is False
    assert looks_like_file_path("def main():") is False
    assert looks_like_file_path("x = 10; y = 20") is False
    assert looks_like_file_path("a" * 300 + ".py") is False


def test_extract_tagged_block_with_surrounding_noise():
    raw_clip = (
        "Вот обновлённый модуль, который решает задачу:\n"
        "```python\n"
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:backend/api/routes.py>\n"
        "from fastapi import APIRouter\n"
        "router = APIRouter()\n"
        "# <VibeCodeHelper.end>\n"
        "```\n"
        "Теперь можно перезапустить сервер!"
    )
    path, cleaned = extract_path_from_code_marker(raw_clip, max_lines=20)
    assert path == "backend/api/routes.py"
    assert cleaned == "from fastapi import APIRouter\nrouter = APIRouter()"
    assert "<VibeCodeHelper.start>" not in cleaned
    assert "<VibeCodeHelper.end>" not in cleaned
    assert "Вот обновлённый модуль" not in cleaned
    assert "перезапустить сервер" not in cleaned


def test_extract_all_tagged_blocks_multi_file():
    multi_response = (
        "Объяснение перед кодом:\n"
        "```python\n"
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:backend/app.py>\n"
        "print('backend')\n"
        "# <VibeCodeHelper.end>\n"
        "```\n"
        "Промежуточный комментарий между блоками.\n"
        "```ts\n"
        "// <VibeCodeHelper.start>\n"
        "// <VibeCodeHelper.file:frontend/main.ts>\n"
        "console.log('frontend');\n"
        "// <VibeCodeHelper.end>\n"
        "```\n"
        "Незавершённый блок в конце должен быть проигнорирован:\n"
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:broken.py>\n"
        "x = 1\n"
    )
    blocks = extract_all_tagged_blocks(multi_response, file_search_window=20)
    assert len(blocks) == 2
    assert blocks[0] == ("backend/app.py", "print('backend')\n")
    assert blocks[1] == ("frontend/main.ts", "console.log('frontend');\n")


def test_self_hosting_tags_inside_string_literals_do_not_split_blocks():
    """Упоминания тегов внутри строковых литералов кода не должны преждевременно обрывать блок."""
    self_code_batch = (
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:vibecode_helper/parser_demo.py>\n"
        'TAG_S = "<VibeCodeHelper.start>"\n'
        'TAG_F = "<VibeCodeHelper.file:demo.py>"\n'
        'TAG_E = "<VibeCodeHelper.end>"\n'
        'EXAMPLE = "# <VibeCodeHelper.end>\\n"\n'
        "def check(line: str) -> bool:\n"
        '    return "<VibeCodeHelper.end>" in line\n'
        "# <VibeCodeHelper.end>\n"
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:vibecode_helper/second.py>\n"
        "VALUE = 123\n"
        "# <VibeCodeHelper.end>\n"
    )
    blocks = extract_all_tagged_blocks(self_code_batch, file_search_window=20)
    assert len(blocks) == 2
    assert blocks[0][0] == "vibecode_helper/parser_demo.py"
    assert 'return "<VibeCodeHelper.end>" in line\n' in blocks[0][1]
    assert blocks[1] == ("vibecode_helper/second.py", "VALUE = 123\n")


def test_extract_tagged_blocks_checked_filters_corrupted():
    mixed_response = (
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:good_module.py>\n"
        "def ok():\n"
        "    return True\n"
        "# <VibeCodeHelper.end>\n"
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:broken_module.py>\n"
        "def broken():\n"
        "Используйте код с осторожностью.\n"
        "return False\n"
        "# <VibeCodeHelper.end>\n"
    )
    valid, skipped = extract_tagged_blocks_checked(
        mixed_response,
        file_search_window=20,
        corrupt_markers=["Используйте код с осторожностью."],
    )
    assert len(valid) == 1
    assert valid[0][0] == "good_module.py"
    assert skipped == ["broken_module.py"]


def test_extract_tagged_block_js_comments_and_missing_end():
    ts_code = (
        "// <VibeCodeHelper.start>\n"
        "// <VibeCodeHelper.file:frontend/src/App.tsx>\n"
        "export const App = () => null;\n"
        "// <VibeCodeHelper.end>\n"
    )
    path_ts, cleaned_ts = extract_path_from_code_marker(ts_code, max_lines=20)
    assert path_ts == "frontend/src/App.tsx"
    assert cleaned_ts == "export const App = () => null;\n"

    incomplete = (
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:broken.py>\n"
        "print(1)\n"
    )
    path_inc, unchanged = extract_path_from_code_marker(incomplete, max_lines=20)
    assert path_inc is None
    assert unchanged == incomplete


def test_extract_path_from_legacy_code_marker():
    py_code = "# ~VibeCodeHelper.file:backend/api/legacy.py~\nfrom fastapi import APIRouter\n"
    path, cleaned = extract_path_from_code_marker(py_code, max_lines=20)
    assert path == "backend/api/legacy.py"
    assert cleaned == "from fastapi import APIRouter\n"

    deep_code = "\n" * 5 + "# ~VibeCodeHelper.file:late.py~\nprint(1)\n"
    path_none, unchanged = extract_path_from_code_marker(deep_code, max_lines=3)
    assert path_none is None
    assert unchanged == deep_code


def test_is_clipboard_just_path():
    assert is_clipboard_just_path("backend/main.py", "backend/main.py") is True
    assert is_clipboard_just_path("1. `backend/main.py`", "backend/main.py") is True
    assert is_clipboard_just_path("print('hello')", "backend/main.py") is False
    assert is_clipboard_just_path("backend/main.py\nprint(1)", "backend/main.py") is False


def test_path_traversal_protection(tmp_path: Path):
    project_root = tmp_path / "my_project"
    project_root.mkdir()

    assert resolve_safe_target(str(project_root), "../secret.txt") is None
    assert resolve_safe_target(str(project_root), "../../Windows/win.ini") is None

    safe = resolve_safe_target(str(project_root), "src/app.py")
    assert safe == (project_root / "src" / "app.py").resolve()


def test_write_and_delete_file_with_cleanup(tmp_path: Path):
    root = str(tmp_path)

    ok, msg, action, old_bytes = write_code_to_file(root, "a/b/c/hello.py", "print('Привет')\n")
    assert ok is True
    assert action == "CREATED"
    assert old_bytes is None

    created_file = tmp_path / "a" / "b" / "c" / "hello.py"
    assert created_file.exists()
    assert created_file.read_text(encoding="utf-8") == "print('Привет')\n"

    ok2, _, action2, old_bytes2 = write_code_to_file(root, "a/b/c/hello.py", "print('Мир')\n")
    assert ok2 is True
    assert action2 == "UPDATED"
    assert old_bytes2 == "print('Привет')\n".encode("utf-8")

    ok_del, _, deleted_bytes = delete_file_and_cleanup(root, created_file, "a/b/c/hello.py")
    assert ok_del is True
    assert deleted_bytes == "print('Мир')\n".encode("utf-8")
    assert not created_file.exists()
    assert not (tmp_path / "a").exists()
# <VibeCodeHelper.end>
