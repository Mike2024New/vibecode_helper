from pathlib import Path
from loguru import logger
from .config import is_frozen_exe


def setup_logger(app_dir: Path, session_id: str):
    log_dir = app_dir / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "vibecode_{time:YYYY-MM-DD}.log"

    logger.remove()
    logger.configure(extra={"session_id": session_id})
    logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <7} | [{extra[session_id]}] | {message}",
        rotation="1 MB",
        retention=5,
        encoding="utf-8",
    )


def ensure_gitignore(root_dir: Path, gitignore_entry: str) -> str | None:
    """Добавляет папку утилиты в .gitignore (только в скомпилированном .exe)."""
    if not is_frozen_exe() or not gitignore_entry:
        return None

    gitignore_path = root_dir / ".gitignore"
    if not gitignore_path.exists() or not gitignore_path.is_file():
        return None

    content = gitignore_path.read_text(encoding="utf-8", errors="replace")
    target_clean = gitignore_entry.strip().rstrip("/")
    existing_lines = {line.strip().rstrip("/") for line in content.splitlines()}

    if target_clean in existing_lines:
        return None

    prefix = "\n" if (content and not content.endswith("\n")) else ""
    block = f"{prefix}\n# VibeCode Helper\n{gitignore_entry}\n"
    with open(gitignore_path, "a", encoding="utf-8", newline="\n") as f:
        f.write(block)

    logger.info(f"Обновлён .gitignore ({gitignore_path}): добавлено {gitignore_entry}")
    return f"[GIT] В .gitignore добавлена папка: {gitignore_entry}"
