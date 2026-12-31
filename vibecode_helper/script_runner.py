import os
import shlex
import subprocess
import sys
from pathlib import Path


def resolve_script_cwd(project_root: str, work_dir: str) -> Path:
    root = Path(project_root).resolve()
    cleaned = (work_dir or "").strip().replace("\\", "/")
    if not cleaned or cleaned == ".":
        return root
    candidate = Path(cleaned)
    return candidate.resolve() if candidate.is_absolute() else (root / cleaned).resolve()


def resolve_executable_path(project_root: str, exec_path: str) -> str:
    cleaned = (exec_path or "").strip()
    if not cleaned:
        return ""
    candidate = Path(cleaned)
    if candidate.is_absolute():
        return str(candidate)
    resolved = (Path(project_root).resolve() / cleaned).resolve()
    return str(resolved) if resolved.exists() else cleaned


def build_script_display_command(script_item: dict) -> str:
    exec_part = (script_item.get("executable") or "").strip()
    cmd_part = (script_item.get("command") or "").strip()
    if exec_part and cmd_part:
        return f'"{exec_part}" {cmd_part}'
    if exec_part:
        return f'"{exec_part}"'
    return cmd_part


def spawn_script_process(script_item: dict, project_root: str) -> subprocess.Popen:
    """Запускает скрипт или системную команду в целевой рабочей папке с живым stdout/stderr."""
    cwd_path = resolve_script_cwd(project_root, script_item.get("work_dir", "."))
    if not cwd_path.exists() or not cwd_path.is_dir():
        raise FileNotFoundError(f"Рабочая папка не найдена: {script_item.get('work_dir', '.')}")

    exec_raw = (script_item.get("executable") or "").strip()
    cmd_raw = (script_item.get("command") or "").strip()
    if not exec_raw and not cmd_raw:
        raise ValueError("Не указана ни команда, ни исполняемый файл.")

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["NO_COLOR"] = "1"
    env["TERM"] = "dumb"

    if sys.platform == "win32":
        user_home = Path.home()
        extra_bins = [
            str(user_home / ".local" / "bin"),
            str(user_home / ".cargo" / "bin"),
            str(Path(sys.executable).resolve().parent),
        ]
        cur_path = env.get("PATH", "")
        missing_bins = [p for p in extra_bins if Path(p).is_dir() and p not in cur_path]
        if missing_bins:
            env["PATH"] = os.pathsep.join(missing_bins) + (os.pathsep + cur_path if cur_path else "")

    kwargs: dict = {
        "cwd": str(cwd_path),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "stdin": subprocess.DEVNULL,
        "env": env,
        "bufsize": 0,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    if exec_raw:
        resolved_exec = resolve_executable_path(project_root, exec_raw)
        if sys.platform == "win32" and resolved_exec.lower().endswith(".ps1"):
            extra = [p.strip('"') for p in shlex.split(cmd_raw, posix=False)] if cmd_raw else []
            args = ["powershell", "-ExecutionPolicy", "Bypass", "-File", resolved_exec, *extra]
        else:
            extra = (
                [p.strip('"') for p in shlex.split(cmd_raw, posix=False)]
                if (cmd_raw and sys.platform == "win32")
                else (shlex.split(cmd_raw) if cmd_raw else [])
            )
            args = [resolved_exec, *extra]
        return subprocess.Popen(args, **kwargs)

    # Если исполняемый файл не задан — запускаем через системный shell (для docker, git, uv, npm и т.д.)
    return subprocess.Popen(cmd_raw, shell=True, **kwargs)
