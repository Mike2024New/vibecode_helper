import sys
import tomllib
from pathlib import Path

FALLBACK_VERSION = "1.3.0"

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

DEFAULT_PROMPTS = [
    {
        "id": "sys_file_marker",
        "name": "Маркер пути в блоках кода (системный)",
        "text": (
            "В первой строке каждого блока кода обязательно указывай относительный путь "
            "к файлу в комментарии строго по формату: ~VibeCodeHelper.file:путь/к/файлу~ "
            "(например: # ~VibeCodeHelper.file:backend/main.py~ или // ~VibeCodeHelper.file:src/app.ts~)."
        ),
        "enabled": True,
        "is_system": True,
    }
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


def get_app_version() -> str:
    """Читает актуальную версию из pyproject.toml (в dev-режиме или внутри собранного .exe)."""
    candidates = [
        get_resource_path("pyproject.toml"),
        Path(__file__).resolve().parent.parent / "pyproject.toml",
    ]
    for toml_path in candidates:
        if toml_path.exists():
            try:
                data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
                version = data.get("project", {}).get("version")
                if version:
                    return str(version).strip()
            except Exception:
                pass
    return FALLBACK_VERSION
