from pathlib import Path
from vibecode_helper.file_ops import (
    apply_search_replace_to_file,
    extract_single_operation_from_marker,
    extract_tagged_operations_checked,
)
from vibecode_helper.history import HistoryManager


def test_parse_and_apply_multiple_search_replace_patches(tmp_path: Path):
    target = tmp_path / "backend" / "service.py"
    target.parent.mkdir(parents=True)
    original_code = (
        "def greet(name: str) -> str:\n"
        "    msg = f'Hello, {name}'\n"
        "    return msg\n\n"
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n"
    )
    target.write_text(original_code, encoding="utf-8")

    diff_clip = (
        "Вот точечные правки:\n"
        "```python\n"
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:backend/service.py>\n"
        "# <VibeCodeHelper.search>\n"
        "    msg = f'Hello, {name}'\n"
        "    return msg\n"
        "# <VibeCodeHelper.replace>\n"
        "    msg = f'Привет, {name}!'\n"
        "    return msg.upper()\n"
        "# <VibeCodeHelper.end_replace>\n"
        "# <VibeCodeHelper.search>\n"
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n"
        "# <VibeCodeHelper.replace>\n"
        "def add(a: int, b: int, c: int = 0) -> int:\n"
        "    return a + b + c\n"
        "# <VibeCodeHelper.end_replace>\n"
        "# <VibeCodeHelper.end>\n"
        "```\n"
    )

    op, _ = extract_single_operation_from_marker(diff_clip, max_lines=20)
    assert op is not None
    assert op.is_diff is True
    assert op.rel_path == "backend/service.py"
    assert len(op.patches) == 2

    history = HistoryManager(max_items=5)
    ok, msg, action, old_raw = apply_search_replace_to_file(
        str(tmp_path), op.rel_path, op.patches
    )
    assert ok is True
    assert action == "UPDATED"
    assert "[ДИФФ ⚡2]" in msg

    updated_text = target.read_text(encoding="utf-8")
    assert "Привет, {name}!" in updated_text
    assert "return a + b + c" in updated_text

    # Проверяем откат диффа через HistoryManager
    entry = history.record(action, str(tmp_path), op.rel_path, old_raw, msg)
    rev_ok, _ = history.revert(entry)
    assert rev_ok is True
    assert target.read_text(encoding="utf-8") == original_code


def test_diff_indent_fallback_ambiguity_and_atomicity(tmp_path: Path):
    target = tmp_path / "logic.py"
    original = (
        "class Worker:\n"
        "    def run(self):\n"
        "        x = 10\n"
        "        return x\n\n"
        "    def helper(self):\n"
        "        return x\n"
    )
    target.write_text(original, encoding="utf-8")

    # 1. Сдвиг отступа в search должен автоматически подгонять отступ в replace
    indented_diff = (
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:logic.py>\n"
        "# <VibeCodeHelper.search>\n"
        "def run(self):\n"
        "    x = 10\n"
        "    return x\n"
        "# <VibeCodeHelper.replace>\n"
        "def run(self):\n"
        "    x = 99\n"
        "    return x * 2\n"
        "# <VibeCodeHelper.end_replace>\n"
        "# <VibeCodeHelper.end>\n"
    )
    op, _ = extract_single_operation_from_marker(indented_diff)
    assert op is not None
    ok, _, _, _ = apply_search_replace_to_file(str(tmp_path), op.rel_path, op.patches)
    assert ok is True
    assert "        x = 99\n        return x * 2" in target.read_text(encoding="utf-8")

    # 2. Атомарность: если 1-й блок валиден, а 2-й не найден — файл не меняется
    snapshot_before = target.read_text(encoding="utf-8")
    broken_batch_diff = (
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:logic.py>\n"
        "# <VibeCodeHelper.search>\n"
        "        x = 99\n"
        "# <VibeCodeHelper.replace>\n"
        "        x = 777\n"
        "# <VibeCodeHelper.end_replace>\n"
        "# <VibeCodeHelper.search>\n"
        "        non_existent_code = True\n"
        "# <VibeCodeHelper.replace>\n"
        "        non_existent_code = False\n"
        "# <VibeCodeHelper.end_replace>\n"
        "# <VibeCodeHelper.end>\n"
    )
    op_bad, _ = extract_single_operation_from_marker(broken_batch_diff)
    assert op_bad is not None
    ok_bad, err_msg, _, _ = apply_search_replace_to_file(
        str(tmp_path), op_bad.rel_path, op_bad.patches
    )
    assert ok_bad is False
    assert "блок #2/2" in err_msg
    assert target.read_text(encoding="utf-8") == snapshot_before


def test_mixed_full_and_diff_operations_in_single_response():
    mixed_clip = (
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:new_file.py>\n"
        "CREATED = True\n"
        "# <VibeCodeHelper.end>\n"
        "# <VibeCodeHelper.start>\n"
        "# <VibeCodeHelper.file:existing.py>\n"
        "# <VibeCodeHelper.search>\n"
        "OLD = 1\n"
        "# <VibeCodeHelper.replace>\n"
        "NEW = 2\n"
        "# <VibeCodeHelper.end_replace>\n"
        "# <VibeCodeHelper.end>\n"
    )
    ops, skipped = extract_tagged_operations_checked(mixed_clip)
    assert skipped == []
    assert len(ops) == 2
    assert ops[0].is_diff is False
    assert ops[0].rel_path == "new_file.py"
    assert ops[1].is_diff is True
    assert ops[1].rel_path == "existing.py"
