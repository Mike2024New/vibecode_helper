import sys
from pathlib import Path

from vibecode_helper.script_runner import (
    build_script_display_command,
    resolve_executable_path,
    resolve_script_cwd,
    spawn_script_process,
)


def test_script_runner_paths_and_execution(tmp_path: Path):
    sub = tmp_path / "tools"
    sub.mkdir()
    script_file = sub / "hello.py"
    script_file.write_text("print('SCRIPT_OK')\n", encoding="utf-8")

    assert resolve_script_cwd(str(tmp_path), "tools") == sub.resolve()
    assert resolve_executable_path(str(tmp_path), "tools/hello.py") == str(script_file.resolve())

    item = {
        "name": "Run Python",
        "work_dir": "tools",
        "executable": sys.executable,
        "command": "hello.py",
    }
    disp = build_script_display_command(item)
    assert "hello.py" in disp

    proc = spawn_script_process(item, str(tmp_path))
    out, _ = proc.communicate(timeout=10)
    assert proc.returncode == 0
    assert b"SCRIPT_OK" in out
