import ctypes
import re
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path
from loguru import logger

CF_HDROP = 15
GMEM_MOVEABLE = 0x0002
GMEM_ZEROINIT = 0x0040


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/*?:"<>|\s]+', "_", name).strip("_")
    return cleaned or "context"


def cleanup_copies_dir(app_dir: Path):
    """Удаляет временную папку copies/ со всеми файлами."""
    copies_dir = app_dir / "copies"
    if copies_dir.exists():
        try:
            shutil.rmtree(copies_dir, ignore_errors=True)
        except Exception as e:
            logger.warning(f"Не удалось очистить папку copies: {e}")


def copy_text_as_file_to_clipboard(
    app_dir: Path, preset_name: str, content: str
) -> tuple[bool, str]:
    """
    Сохраняет текст во временный .txt файл в папке app_dir/copies/
    и помещает его в буфер обмена Windows как файл (CF_HDROP).
    """
    if sys.platform != "win32":
        return False, "Копирование как файл поддерживается только на Windows."

    copies_dir = app_dir / "copies"
    try:
        # Очищаем предыдущие временные файлы перед созданием нового
        if copies_dir.exists():
            for old_item in copies_dir.iterdir():
                try:
                    if old_item.is_file():
                        old_item.unlink()
                except Exception:
                    pass
        else:
            copies_dir.mkdir(parents=True, exist_ok=True)

        safe_name = sanitize_filename(preset_name)
        timestamp = datetime.now().strftime("%H%M%S")
        temp_file = (copies_dir / f"{safe_name}_{timestamp}.txt").resolve()

        safe_content = content.encode("utf-8", errors="replace").decode("utf-8")
        with open(temp_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(safe_content)

        _put_file_path_into_win_clipboard(str(temp_file))
        return True, temp_file.name

    except Exception as e:
        logger.exception(f"Ошибка при копировании контекста как файла: {e}")
        return False, f"Ошибка буфера: {e}"


def _put_file_path_into_win_clipboard(file_path_str: str):
    """Формирует структуру DROPFILES (CF_HDROP) в глобальной памяти Windows."""
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = ctypes.c_bool
    user32.EmptyClipboard.restype = ctypes.c_bool
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.restype = ctypes.c_bool

    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = ctypes.c_bool
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]

    # Заголовок DROPFILES (20 байт): pFiles=20, pt=(0,0), fNC=0, fWide=1 (UTF-16LE)
    header = struct.pack("IiiII", 20, 0, 0, 0, 1)
    encoded_files = (file_path_str + "\0\0").encode("utf-16le")
    payload = header + encoded_files

    h_global = kernel32.GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT, len(payload))
    if not h_global:
        raise MemoryError("GlobalAlloc failed")

    ptr = kernel32.GlobalLock(h_global)
    if not ptr:
        kernel32.GlobalFree(h_global)
        raise MemoryError("GlobalLock failed")

    try:
        ctypes.memmove(ptr, payload, len(payload))
    finally:
        kernel32.GlobalUnlock(h_global)

    if not user32.OpenClipboard(None):
        kernel32.GlobalFree(h_global)
        raise OSError("Не удалось открыть буфер обмена Windows")

    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(CF_HDROP, h_global):
            kernel32.GlobalFree(h_global)
            raise OSError("Не удалось записать CF_HDROP в буфер обмена")
    finally:
        user32.CloseClipboard()
