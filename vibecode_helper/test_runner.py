import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


def detect_project_test_command(project_root: str) -> tuple[str, str]:
    """
    Определяет оптимальную команду запуска pytest в целевом проекте:
    1) Локальный .venv / venv / env (pytest.exe или python.exe -m pytest)
    2) uv run pytest -v (если установлен uv)
    3) Глобальный pytest -v
    Возвращает: (команда_строкой, пояснение_источника).
    """
    root = Path(project_root).resolve()
    venv_names = (".venv", "venv", "env")

    if sys.platform == "win32":
        for vname in venv_names:
            pytest_exe = root / vname / "Scripts" / "pytest.exe"
            if pytest_exe.is_file():
                return f'"{vname}\\Scripts\\pytest.exe" -v', f"локальный {vname} (pytest.exe)"

            py_exe = root / vname / "Scripts" / "python.exe"
            if py_exe.is_file():
                return f'"{vname}\\Scripts\\python.exe" -m pytest -v', f"локальный {vname} (python -m pytest)"
    else:
        for vname in venv_names:
            pytest_bin = root / vname / "bin" / "pytest"
            if pytest_bin.is_file():
                return f'"{vname}/bin/pytest" -v', f"локальный {vname}"

            py_bin = root / vname / "bin" / "python"
            if py_bin.is_file():
                return f'"{vname}/bin/python" -m pytest -v', f"локальный {vname}"

    if shutil.which("uv"):
        return "uv run pytest -v", "uv (из PATH)"

    if shutil.which("pytest"):
        return "pytest -v", "системный pytest (из PATH)"

    return "pytest -v", "не найден .venv или uv (укажите путь вручную)"


def parse_command_args(command_str: str) -> list[str]:
    """Разбирает строку команды в список аргументов для subprocess.Popen."""
    cleaned = command_str.strip()
    if not cleaned:
        return []
    if sys.platform == "win32":
        parts = shlex.split(cleaned, posix=False)
        return [p.strip('"') for p in parts if p.strip('"')]
    return shlex.split(cleaned)


def spawn_test_process(command_str: str, project_root: str) -> subprocess.Popen:
    """Запускает процесс тестирования с небуферизованным выводом stdout+stderr."""
    args = parse_command_args(command_str)
    if not args:
        raise ValueError("Пустая команда запуска тестов.")

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["NO_COLOR"] = "1"
    env["TERM"] = "dumb"

    kwargs: dict = {
        "cwd": str(Path(project_root).resolve()),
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
