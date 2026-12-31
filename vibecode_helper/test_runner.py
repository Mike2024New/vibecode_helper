import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


def _resolve_subpath(project_root: str, rel_or_abs: str) -> Path:
    root = Path(project_root).resolve()
    cleaned = (rel_or_abs or "").strip().replace("\\", "/")
    if not cleaned or cleaned == ".":
        return root
    candidate = Path(cleaned)
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / cleaned).resolve()


def _find_venv_pytest_cmd(venv_dir: Path, extra_args: str) -> tuple[str, str] | None:
    if not venv_dir.exists() or not venv_dir.is_dir():
        return None
    args_suffix = f" {extra_args.strip()}" if extra_args.strip() else ""
    if sys.platform == "win32":
        pytest_exe = venv_dir / "Scripts" / "pytest.exe"
        if pytest_exe.is_file():
            return f'"{pytest_exe}"{args_suffix}', f"{venv_dir.name} (pytest.exe)"
        py_exe = venv_dir / "Scripts" / "python.exe"
        if py_exe.is_file():
            return f'"{py_exe}" -m pytest{args_suffix}', f"{venv_dir.name} (python -m pytest)"
    else:
        pytest_bin = venv_dir / "bin" / "pytest"
        if pytest_bin.is_file():
            return f'"{pytest_bin}"{args_suffix}', f"{venv_dir.name} (pytest)"
        py_bin = venv_dir / "bin" / "python"
        if py_bin.is_file():
            return f'"{py_bin}" -m pytest{args_suffix}', f"{venv_dir.name} (python -m pytest)"
    return None


def detect_project_test_command(
    project_root: str,
    work_dir: str = ".",
    venv_path: str = "",
    pytest_args: str = "-v",
) -> tuple[str, str]:
    """
    Определяет команду запуска pytest для заданной рабочей папки и .venv:
    1) Явно указанный venv_path (если задан в профиле)
    2) Локальный .venv / venv / env внутри work_dir (или в корне project_root)
    3) uv run pytest <args>
    4) Глобальный pytest <args>
    """
    root = Path(project_root).resolve()
    cwd_path = _resolve_subpath(project_root, work_dir)
    if not cwd_path.exists():
        cwd_path = root

    clean_args = (pytest_args or "-v").strip()
    args_suffix = f" {clean_args}" if clean_args else ""

    if venv_path.strip():
        explicit_venv = _resolve_subpath(project_root, venv_path)
        found_explicit = _find_venv_pytest_cmd(explicit_venv, clean_args)
        if found_explicit:
            return found_explicit[0], f"профиль: {found_explicit[1]}"

    search_dirs = [cwd_path] if cwd_path == root else [cwd_path, root]
    for base_dir in search_dirs:
        for vname in (".venv", "venv", "env"):
            found = _find_venv_pytest_cmd(base_dir / vname, clean_args)
            if found:
                rel_base = "." if base_dir == root else base_dir.relative_to(root).as_posix()
                loc_hint = f"{rel_base}/{vname}" if rel_base != "." else vname
                return found[0], f"локальный {loc_hint}"

    if shutil.which("uv"):
        return f"uv run pytest{args_suffix}", "uv (из PATH)"

    if shutil.which("pytest"):
        return f"pytest{args_suffix}", "системный pytest (из PATH)"

    return f"pytest{args_suffix}", "не найден .venv или uv"


def parse_command_args(command_str: str) -> list[str]:
    cleaned = command_str.strip()
    if not cleaned:
        return []
    if sys.platform == "win32":
        parts = shlex.split(cleaned, posix=False)
        return [p.strip('"') for p in parts if p.strip('"')]
    return shlex.split(cleaned)


def spawn_test_process(
    command_str: str, project_root: str, work_dir: str = "."
) -> subprocess.Popen:
    """Запускает процесс тестирования в указанной рабочей директории с небуферизованным выводом."""
    args = parse_command_args(command_str)
    if not args:
        raise ValueError("Пустая команда запуска тестов.")

    cwd_path = _resolve_subpath(project_root, work_dir)
    if not cwd_path.exists() or not cwd_path.is_dir():
        raise FileNotFoundError(f"Рабочая папка тестов не найдена: {work_dir}")

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["NO_COLOR"] = "1"
    env["TERM"] = "dumb"

    kwargs: dict = {
        "cwd": str(cwd_path),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "stdin": subprocess.DEVNULL,
        "env": env,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "bufsize": 1,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    return subprocess.Popen(args, **kwargs)
