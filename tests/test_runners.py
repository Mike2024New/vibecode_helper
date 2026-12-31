import sys
from pathlib import Path

from vibecode_helper.script_runner import (
    build_script_display_command,
    resolve_executable_path,
    resolve_script_cwd,
    spawn_script_process,
)
from vibecode_helper.test_runner import detect_project_test_command


def test_detect_project_test_command_for_subproject_venv(tmp_path: Path):
    backend_dir = tmp_path / "backend"
    backend_dir.mkdir()

    if sys.platform == "win32":
        venv_pytest = backend_dir / ".venv" / "Scripts" / "pytest.exe"
    else:
        venv_pytest = backend_dir / ".venv" / "bin" / "pytest"

    venv_pytest.parent.mkdir(parents=True)
    venv_pytest.write_bytes(b"fake")

    cmd, hint = detect_project_test_command(
        str(tmp_path), work_dir="backend", venv_path="", pytest_args="-v -x"
    )
    assert str(venv_pytest) in cmd
    assert cmd.endswith("-v -x")
    assert "backend/.venv" in hint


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
    assert "SCRIPT_OK" in out
