from pathlib import Path
from vibecode_helper.file_ops import delete_file_and_cleanup, write_code_to_file
from vibecode_helper.history import HistoryManager


def test_history_revert_created_updated_deleted(tmp_path: Path):
    root = str(tmp_path)
    history = HistoryManager(max_items=5)

    # --- Сценарий 1: Создание файла и его откат (удаление) ---
    ok, msg, action, old_raw = write_code_to_file(root, "new_dir/test.txt", "version 1")
    entry_create = history.record(action, root, "new_dir/test.txt", old_raw, msg)

    target = tmp_path / "new_dir" / "test.txt"
    assert target.exists()

    rev_ok, _ = history.revert(entry_create)
    assert rev_ok is True
    assert not target.exists()
    assert not (tmp_path / "new_dir").exists()
    assert entry_create.reverted is True

    # Повторный откат той же записи должен отклоняться
    rev_again, _ = history.revert(entry_create)
    assert rev_again is False

    # --- Сценарий 2: Обновление файла и возврат старой версии ---
    write_code_to_file(root, "config.ini", "debug=false")
    ok_u, msg_u, act_u, old_u = write_code_to_file(root, "config.ini", "debug=true")
    entry_update = history.record(act_u, root, "config.ini", old_u, msg_u)

    assert (tmp_path / "config.ini").read_text(encoding="utf-8") == "debug=true"
    history.revert(entry_update)
    assert (tmp_path / "config.ini").read_text(encoding="utf-8") == "debug=false"

    # --- Сценарий 3: Удаление файла и его воскрешение ---
    ok_d, msg_d, old_d = delete_file_and_cleanup(root, tmp_path / "config.ini", "config.ini")
    entry_delete = history.record("DELETED", root, "config.ini", old_d, msg_d)
    assert not (tmp_path / "config.ini").exists()

    history.revert(entry_delete)
    assert (tmp_path / "config.ini").exists()
    assert (tmp_path / "config.ini").read_text(encoding="utf-8") == "debug=false"


def test_history_limit():
    history = HistoryManager(max_items=3)
    for i in range(5):
        history.record("CREATED", "/tmp", f"file_{i}.py", None, "msg")

    assert len(history.entries) == 3
    assert history.entries[0].rel_path == "file_4.py"

    history.set_limit(2)
    assert len(history.entries) == 2


def test_history_clear():
    history = HistoryManager(max_items=5)
    history.record("CREATED", "/tmp", "a.py", None, "msg1")
    history.record("UPDATED", "/tmp", "b.py", b"old", "msg2")
    assert len(history.entries) == 2

    history.clear()
    assert len(history.entries) == 0

    # После очистки стек продолжает нормально принимать новые записи
    history.record("DELETED", "/tmp", "c.py", b"data", "msg3")
    assert len(history.entries) == 1
    assert history.entries[0].rel_path == "c.py"
