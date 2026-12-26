import sys
from pathlib import Path

DEFAULT_GLOBAL_EXCLUDES = [
    ".git",
    ".idea",
    ".vscode",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "node_modules",
    ".next",
    "dist",
    "copies",
    "build",
    ".env",
    ".env.*",
    "*.pyc",
    "*.pyo",
    "*.exe",
    "*.dll",
    "*.so",
    "*.db",
    "*.sqlite",
    "*.sqlite3",
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.gif",
    "*.ico",
    "*.pdf",
    "*.zip",
    "*.tar",
    "*.gz",
    "package-lock.json",
    "yarn.lock",
    "poetry.lock",
    "uv.lock",
]

DEFAULT_PRESETS = [
    {
        "name": "Весь проект",
        "start_path": ".",
        "patterns": "*.log, *.bak",
        "include_only": False,
    },
    {
        "name": "Логи (.log)",
        "start_path": ".",
        "patterns": "*.log",
        "include_only": True,
    },
]


def is_frozen_exe() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_app_executable_path() -> Path:
    if is_frozen_exe():
        return Path(sys.executable).resolve()
    return Path(__file__).resolve().parent.parent / "main.py"


def get_resource_path(relative_path: str) -> Path:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base_path / relative_path
