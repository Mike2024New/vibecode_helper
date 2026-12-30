from pathlib import Path
from vibecode_helper.file_ops import delete_file_and_cleanup, write_code_to_file
from vibecode_helper.history import BatchItemSnapshot, HistoryManager
from vibecode_helper.ui.batch_paste import build_failed_files_report


def test_history_revert_created_updated_deleted(tmp_path: Path):
    root = str(tmp_path)
    history = HistoryManager(max_items=5)

    ok, msg, action, old_raw = write_code_to_file(root, "new_dir/test.txt", "version 1")
    entry_create = history.record(action, root, "new_dir/test.txt", old_raw, msg)

    target = tmp_path / "new_dir" / "test.txt"
    assert target.exists()

    rev_ok, _ = history.revert(entry_create)
    assert rev_ok is True
    assert not target.exists()
    assert not (tmp_path / "new_dir").exists()
    assert entry_create.reverted is True

    rev_again, _ = history.revert(entry_create)
    assert rev_again is False

    write_code_to_file(root, "config.ini", "debug=false")
    ok_u, msg_u, act_u, old_u = write_code_to_file(root, "config.ini", "debug=true")
    entry_update = history.record(act_u, root, "config.ini", old_u, msg_u)

    assert (tmp_path / "config.ini").read_text(encoding="utf-8") == "debug=true"
    history.revert(entry_update)
    assert (tmp_path / "config.ini").read_text(encoding="utf-8") == "debug=false"

    ok_d, msg_d, old_d = delete_file_and_cleanup(root, tmp_path / "config.ini", "config.ini")
    entry_delete = history.record("DELETED", root, "config.ini", old_d, msg_d)
    assert not (tmp_path / "config.ini").exists()

    history.revert(entry_delete)
    assert (tmp_path / "config.ini").exists()
    assert (tmp_path / "config.ini").read_text(encoding="utf-8") == "debug=false"


def test_history_revert_batch_cluster_and_error_report(tmp_path: Path):
    root = str(tmp_path)
    history = HistoryManager(max_items=5)

    existing = tmp_path / "existing.py"
    existing.write_text("v1\n", encoding="utf-8")

    _, _, act1, old1 = write_code_to_file(root, "existing.py", "v2\n")
    _, _, act2, old2 = write_code_to_file(root, "pkg/created.py", "new\n")

    report = build_failed_files_report(
        [
            ("file_1.py", "обрыв разметки чата"),
            ("file_2.py", "фрагмент search не найден"),
        ],
        saved_count=2,
    )
    assert "Удалось скопировать всё кроме файлов:" in report
    assert "- file_1.py  - большой нужно поделить на подфайлы" in report
    assert "- file_2.py  - фрагмент search не найден пришли весь файл полностью" in report

    batch_entry = history.record_batch(
        project_root=root,
        items=[
            BatchItemSnapshot(action_type=act1, rel_path="existing.py", old_bytes=old1),
            BatchItemSnapshot(action_type=act2, rel_path="pkg/created.py", old_bytes=old2),
            BatchItemSnapshot(
                action_type="FAILED",
                rel_path="broken.py",
                old_bytes=None,
                reverted=True,
                error_note="фрагмент search не найден",
            ),
        ],
        summary="Смешанный пакет",
        error_report=report,
    )

    assert batch_entry.action_type == "BATCH"
    assert batch_entry.expanded is True
    assert "⚠ 1 ош." in batch_entry.rel_path
    assert batch_entry.error_report == report

    ok_item, _ = history.revert_batch_item(batch_entry, 1)
    assert ok_item is True
    assert batch_entry.batch_items[1].reverted is True
    assert not (tmp_path / "pkg" / "created.py").exists()
    assert existing.read_text(encoding="utf-8") == "v2\n"
    assert batch_entry.reverted is False

    ok_item2, _ = history.revert_batch_item(batch_entry, 0)
    assert ok_item2 is True
    assert existing.read_text(encoding="utf-8") == "v1\n"
    assert batch_entry.reverted is True


def test_history_failed_entry_cannot_be_reverted():
    history = HistoryManager(max_items=5)
    report = build_failed_files_report(["bad_file.py"], saved_count=0)
    failed_entry = history.record(
        "FAILED", "/tmp", "bad_file.py", None, "ошибка диффа", error_report=report
    )
    assert failed_entry.reverted is True
    assert failed_entry.error_report == report
    ok, _ = history.revert(failed_entry)
    assert ok is False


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

    history.record("DELETED", "/tmp", "c.py", b"data", "msg3")
    assert len(history.entries) == 1
    assert history.entries[0].rel_path == "c.py"
