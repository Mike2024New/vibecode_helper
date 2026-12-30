import re
import sys
import tomllib
from pathlib import Path

FALLBACK_VERSION = "1.5.0"
DEFAULT_TAG_PREFIX = "VibeCodeHelper"

DEFAULT_CORRUPT_MARKERS = [
    "Используйте код с осторожностью.",
    "Use code with caution.",
]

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
    "models",
    "build",
    ".env",
    ".env.*",
    "*.pyc",
    "*.pyo",
    "*.onnx",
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
        "selected": False,
    },
    {
        "name": "Логи (.log)",
        "start_path": ".",
        "patterns": "*.log",
        "include_only": True,
        "selected": False,
    },
]


def sanitize_tag_prefix(raw_prefix: str | None) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", (raw_prefix or "").strip())
    return cleaned or DEFAULT_TAG_PREFIX


def build_system_prompt_text(tag_prefix: str = DEFAULT_TAG_PREFIX) -> str:
    prefix = sanitize_tag_prefix(tag_prefix)
    t_start = f"<{prefix}.start>"
    t_file = f"<{prefix}.file:путь/к/файлу>"
    t_search = f"<{prefix}.search>"
    t_replace = f"<{prefix}.replace>"
    t_end_replace = f"<{prefix}.end_replace>"
    t_end = f"<{prefix}.end>"

    return (
        "ОФОРМЛЕНИЕ КОДА В ОТВЕТЕ (ОБЯЗАТЕЛЬНО):\n"
        "1. Всегда оборачивай каждый файл или блок изменений в стандартный Markdown-блок кода "
        "(```python, ```ts, ```json и т.д.), чтобы в чате корректно работала кнопка копирования и не ломалась разметка.\n"
        "2. Внутри Markdown-блока используй служебные теги в виде комментариев для языка файла.\n\n"
        "РЕЖИМ А — ТОЧЕЧНЫЕ ПРАВКИ / ДИФФЫ (предпочтительно для существующих файлов, можно до 15 файлов за ответ):\n"
        "Указывай только изменяемые фрагменты через парные блоки поиска и замены:\n"
        f"# {t_start}\n"
        f"# {t_file}\n"
        f"# {t_search}\n"
        "точный фрагмент старого кода с уникальным контекстом (2–5 строк)\n"
        f"# {t_replace}\n"
        "новый вариант этого фрагмента\n"
        f"# {t_end_replace}\n"
        f"# {t_end}\n"
        "(Внутри одного файла можно указать несколько блоков search/replace подряд; блок search должен однозначно встречаться в файле ровно 1 раз.)\n\n"
        "РЕЖИМ Б — НОВЫЙ ФАЙЛ ИЛИ ПОЛНАЯ ПЕРЕЗАПИСЬ (для новых файлов или при изменении >60% файла, до 5 файлов за ответ):\n"
        f"# {t_start}\n"
        f"# {t_file}\n"
        "...полный код файла...\n"
        f"# {t_end}"
    )


def build_default_prompts(tag_prefix: str = DEFAULT_TAG_PREFIX) -> list[dict]:
    return [
        {
            "id": "sys_file_marker",
            "name": "Теги файлов и диффов + Markdown (системный)",
            "text": build_system_prompt_text(tag_prefix),
            "enabled": True,
            "is_system": True,
        }
    ]


DEFAULT_PROMPTS = build_default_prompts(DEFAULT_TAG_PREFIX)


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
